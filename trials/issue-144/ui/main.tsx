import React, {useEffect, useRef, useState} from "react";
import {createRoot} from "react-dom/client";
import {useVirtualizer} from "@tanstack/react-virtual";
import "./style.css";

type Kind = "Rule" | "Recommendation" | "Resource" | "Question";
type Json = null | boolean | number | string | Json[] | {[key: string]: Json};
type Element = {id: string; number: number; kind: Kind; title: string; text: string; details: Record<string, Json>};
type Edge = {kind: "Parent" | "Reference"; target: string};
type NodeData = {id: string; revision: string; editable: boolean; alias: string; title: string; next_number: number; imports: Edge[]; elements: Element[]};
type Summary = {key: string; title: string; revision: string; alias: string; editable: boolean};
type Snapshot = {key: string; expected: string; node: NodeData};
type Neighbor = {key: string; kind: Edge["kind"]; available: boolean; node: Summary | null};
type Match = {address: string; key: string; node_id: string; revision: string; element_id: string; title: string; kind: Kind};
type Resolution = {status: string; matches: Match[]; total: number; missing: string[]};
type Command = {key: string; expected: string; action: "add" | "edit" | "remove" | "link" | "unlink"; element_id?: string; kind?: Kind; title?: string; text?: string; details?: Record<string, Json>; edge?: Edge};
type Preview = {key: string; before: NodeData; after: NodeData; expected: string; applied: boolean};
type Direction = "imports" | "consumers";
type Occurrence = {path: string; chain: string[]; key: string; node: Summary | null; kind?: Edge["kind"]; depth: number; source?: string; cycle?: boolean};
const token = location.hash.slice(1);
async function api<T>(path: string, body?: Command): Promise<T> {
  const response = await fetch("/api/" + path, {
    method: body ? "POST" : "GET",
    headers: {"x-trial-token": token, ...(body ? {"Content-Type": "application/json"} : {})},
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await response.json();
  if (!response.ok) throw Error(response.status + ": " + (typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail)));
  return data as T;
}
const fresh = (kind: Kind = "Rule"): Element => ({id: "", number: 0, kind, title: "", text: "", details: {}});
const kinds: Kind[] = ["Rule", "Recommendation", "Resource", "Question"];

function Field({value, onChange}: {value: Json; onChange: (v: Json) => void}) {
  if (Array.isArray(value)) return <div className="nested">{value.map((v, i) => <div key={i} className="field"><Field value={v} onChange={next => onChange(value.map((x,j) => j===i?next:x))}/><button onClick={() => onChange(value.filter((_,j)=>j!==i))}>−</button></div>)}<button onClick={() => onChange([...value,""])}>+ Item</button></div>;
  if (value !== null && typeof value === "object") return <div className="nested">{Object.entries(value).map(([k,v]) => <label key={k}>{k}<Field value={v} onChange={next=>onChange({...value,[k]:next})}/></label>)}</div>;
  if (typeof value === "boolean") return <input type="checkbox" checked={value} onChange={e=>onChange(e.target.checked)}/>;
  if (typeof value === "number") return <input type="number" value={value} onChange={e=>onChange(Number(e.target.value))}/>;
  return <input value={value ?? ""} onChange={e=>onChange(e.target.value)}/>;
}

function App() {
  const [catalog, setCatalog] = useState<Summary[]>([]);
  const [search, setSearch] = useState("");
  const [mode, setMode] = useState<"project" | Direction>("imports");
  const [anchor, setAnchor] = useState("dispatcher--draft");
  const [opened, setOpened] = useState<Record<string, Neighbor[]>>({});
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [draft, setDraft] = useState<Element | null>(null);
  const [dirty, setDirty] = useState(false);
  const [edge, setEdge] = useState<Occurrence | null>(null);
  const [address, setAddress] = useState("");
  const [resolution, setResolution] = useState<Resolution | null>(null);
  const [preview, setPreview] = useState<{command: Command; result: Preview} | null>(null);
  const [target, setTarget] = useState("");
  const [edgeKind, setEdgeKind] = useState<Edge["kind"]>("Parent");
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const scroll = useRef<HTMLDivElement>(null);
  const loadSeq = useRef(0);
  const graphSeq = useRef(0);
  const selectedKey = snapshot?.key;
  const rows: Occurrence[] = [];
  function append(o: Occurrence) {
    rows.push(o);
    if (rows.length >= 1000 || o.depth >= 20 || o.cycle || !o.node) return;
    for (const n of opened[o.path] ?? []) {
      if (rows.length >= 1000) break;
      append({path: o.path + "/" + n.kind + ":" + n.key, chain: [...o.chain,n.key],
        key:n.key,node:n.node,kind:n.kind,depth:o.depth+1,source:o.key,cycle:o.chain.includes(n.key)});
    }
  }
  if (mode === "project" || search.trim()) {
    for (const n of catalog.filter(n=>(n.title+" "+n.alias+" "+n.key).toLowerCase().includes(search.toLowerCase()))) {
      rows.push({path:n.key,chain:[n.key],key:n.key,node:n,depth:0});
    }
  } else {
    const root = catalog.find(n=>n.key===anchor);
    if(root) append({path:root.key,chain:[root.key],key:root.key,node:root,depth:0});
  }
  const virtual = useVirtualizer({count:rows.length,getScrollElement:()=>scroll.current,estimateSize:()=>42,overscan:8,getItemKey:i=>rows[i].path});

  async function loadProject() {
    const data = await api<Summary[]>("project");
    setCatalog(data);
    return data;
  }
  function discardOK() { return !(dirty || preview) || confirm("Discard the unapplied editor changes?"); }
  async function select(key:string, elementId?:string, force=false) {
    if (!force && !discardOK()) return;
    const seq = ++loadSeq.current;
    try {
      const data = await api<Snapshot>("node/"+encodeURIComponent(key));
      if(seq!==loadSeq.current) return;
      setSnapshot(data); setDraft(elementId?data.node.elements.find(e=>e.id===elementId)??null:null);
      setEdge(null); setDirty(false); setPreview(null); setAddress(""); setResolution(null); setError("");
    } catch(e) { if(seq===loadSeq.current) setError(String(e)); }
  }
  async function expand(o:Occurrence) {
    if (mode==="project" || o.cycle || !o.node) return;
    if (opened[o.path]) {
      setOpened(prev=>{const next={...prev}; for(const p of Object.keys(next)) if(p===o.path||p.startsWith(o.path+"/")) delete next[p]; return next;});
      return;
    }
    const seq=graphSeq.current;
    try {
      const data=await api<Neighbor[]>("graph/"+encodeURIComponent(o.key)+"?direction="+mode);
      if(seq===graphSeq.current) setOpened(prev=>({...prev,[o.path]:data}));
    } catch(e) {setError(String(e));}
  }
  async function navigate(modeNext: "project"|Direction, key=anchor) {
    const seq=++graphSeq.current;
    setMode(modeNext);setAnchor(key);setSearch("");setOpened({});
    if(modeNext!=="project") try{
      const data=await api<Neighbor[]>("graph/"+encodeURIComponent(key)+"?direction="+modeNext);
      if(seq===graphSeq.current) setOpened({[key]:data});
    }catch(e){setError(String(e));}
  }
  useEffect(()=>{
    loadProject().then(data=>{
      if(data.some(n=>n.key==="dispatcher--draft")) {void select("dispatcher--draft",undefined,true); void navigate("imports","dispatcher--draft");}
    }).catch(e=>setError(String(e)));
  },[]);
  async function reload() {
    if (!discardOK()) return;
    try { await loadProject(); if(selectedKey) await select(selectedKey,undefined,true); await navigate(mode,anchor);setNotice("Reloaded from YAML."); }
    catch(e){setError(String(e));}
  }
  function change(patch:Partial<Element>) {setDraft(prev=>prev?{...prev,...patch}:prev);setDirty(true);setPreview(null);}
  function edit(e:Element) { if(discardOK()){setDraft(structuredClone(e));setDirty(false);setPreview(null);setEdge(null);} }
  function add() {if(discardOK()){setDraft(fresh());setDirty(true);setPreview(null);setEdge(null);}}
  async function lookup(completion:boolean) {
    if(!selectedKey)return;
    try {setResolution(await api<Resolution>("resolve/"+encodeURIComponent(selectedKey)+"?"+new URLSearchParams({address,completion:String(completion)})));setError("");}
    catch(e){setError(String(e));}
  }
  function command(action:Command["action"], link?:Edge):Command|null {
    if(!snapshot)return null;
    return {key:snapshot.key,expected:snapshot.expected,action,
      ...(draft ? {element_id:draft.id||undefined,kind:draft.kind,title:draft.title,text:draft.text,details:draft.details}:{}),
      ...(link?{edge:link}:{})};
  }
  async function propose(cmd:Command|null) {
    if(!cmd)return;
    setBusy(true);setError("");setNotice("");setPreview(null);
    try{setPreview({command:cmd,result:await api<Preview>("preview",cmd)});}
    catch(e){setError(String(e));}finally{setBusy(false);}
  }
  async function apply() {
    if(!preview)return;
    setBusy(true);setError("");setNotice("");
    try {
      const result=await api<Preview>("apply",preview.command);
      const elementId=preview.command.action==="add"?result.after.elements.at(-1)?.id:preview.command.element_id;
      setDirty(false);setPreview(null); await select(result.key,elementId,true);await loadProject();await navigate(mode,anchor);
      setNotice("Applied to YAML. CLI reads the same file.");
    }catch(e){setError(String(e));}finally{setBusy(false);}
  }
  function inspect(o:Occurrence) {
    if(!discardOK())return;
    if(o.source){++loadSeq.current;setEdge(o);setDraft(null);setDirty(false);setPreview(null);setError("");}
    else void select(o.key,undefined,true);
  }
  const n=snapshot?.node;
  const locked=busy||!n?.editable;
  return <>
    <header><div><strong>ContextCanon</strong><span className="tag">#144 technology trial</span></div><div className="toolbar"><button onClick={reload}>Reload YAML</button><span className="muted">Synthetic workspace · no production writes</span></div></header>
    <main>
      <aside><div className="navhead"><h2>Navigator</h2><input aria-label="Search nodes" placeholder="Search nodes / aliases" value={search} onChange={e=>setSearch(e.target.value)}/>
      <div className="tabs">{(["project","imports","consumers"] as const).map(m=><button key={m} className={mode===m?"active":""} onClick={()=>navigate(m,selectedKey??anchor)}>{m}</button>)}</div>
      <small>Expand occurrences. Select title for node; select edge badge for relationship.</small></div>
      <div ref={scroll} className="tree" aria-label="Graph navigator"><div style={{height:virtual.getTotalSize(),position:"relative"}}>{virtual.getVirtualItems().map(v=>{
        const o=rows[v.index];return <div key={o.path} className={"tree-row "+(o.key===selectedKey?"selected":"")} style={{position:"absolute",top:0,left:0,right:0,transform:"translateY("+v.start+"px)",paddingLeft:8+o.depth*17}}>
          <button className="toggle" aria-label={(opened[o.path]?"Collapse ":"Expand ")+o.key} disabled={mode==="project"||!!search||!!o.cycle||!o.node} onClick={()=>expand(o)}>{o.cycle?"↻":opened[o.path]?"▾":"▸"}</button>
          <button className="node" disabled={!o.node} title={o.path} onClick={()=>select(o.key)}><b>{o.node?.title??o.key}</b><small>{o.node?.alias} · {o.node?.revision??"unavailable"}</small></button>
          {o.kind&&<button className="edge" onClick={()=>inspect(o)}>{o.kind}</button>}
        </div>;
      })}</div></div><footer>{rows.length} visible occurrences · lazy expansion · max depth 20</footer></aside>
      <article>
        {error&&<div role="alert" className="error">{error}{error.startsWith("Error: 409")&&<p>Your editor values have not been overwritten. Copy them if needed, then reload YAML.</p>}</div>}
        {notice&&<div role="status" className="notice">{notice}</div>}
        {edge?<section><div className="eyebrow">Relationship inspector</div><h1>{edge.kind}</h1><p><b>{mode==="consumers"?edge.key:edge.source}</b> → <b>{mode==="consumers"?edge.source:edge.key}</b></p><p>Target binding: {mode==="consumers"?edge.source:edge.key}. {edge.node?"Available occurrence.":"Unavailable target."} {edge.cycle?"Cycle, expansion stopped.":""}</p><p>{edge.kind==="Parent"?"Normative relationship label; no production composition is implemented.":"Informational relationship label."}</p><p className="muted">Path: {edge.chain.join(" → ")}</p><button disabled={!edge.node} onClick={()=>select(edge.key)}>Open node</button> <button onClick={()=>select(edge.source!)}>Open adjacent node</button></section>:
        n&&<><div className="eyebrow">Node · {n.alias} · {n.revision} · {n.editable?"editable draft":"read-only fixture revision"}</div><h1>{n.title}</h1>
        <div className="toolbar"><button onClick={()=>navigate("imports",selectedKey!)}>Imports from here</button><button onClick={()=>navigate("consumers",selectedKey!)}>Consumers of this revision</button></div>
        <section><h2>Address explorer</h2><div className="toolbar"><input aria-label="Element address" placeholder="DW#17 or #1" value={address} onChange={e=>{setAddress(e.target.value);setResolution(null);}} onKeyDown={e=>{if(e.key==="Enter")void lookup(false);}}/><button onClick={()=>lookup(false)}>Resolve</button><button onClick={()=>lookup(true)}>Complete</button></div>
          {resolution&&<div><b>{resolution.status}</b> · {resolution.total} matches {resolution.missing.length>0&&<p>Missing: {resolution.missing.join(", ")}</p>}{resolution.matches.map(m=><button className="match" key={m.key+m.element_id} onClick={()=>select(m.key,m.element_id)}>{m.address} · {m.title} <small>{m.key} · {m.kind}</small></button>)}</div>}
        </section>
        <section><div className="toolbar spread"><h2>Elements</h2><button disabled={locked} onClick={add}>+ Rule / element</button></div>
          <div className="elements">{n.elements.map(e=><button className={draft?.id===e.id?"active":""} key={e.id} onClick={()=>edit(e)}><small>#{e.number} · {e.kind}</small><b>{e.title}</b></button>)}</div>
          {draft&&<div className="editor"><div className="eyebrow">{draft.id?"#"+draft.number:"New element"}</div><fieldset disabled={!n.editable||busy}>
            <label>Kind<select value={draft.kind} onChange={e=>change({kind:e.target.value as Kind})}>{kinds.map(k=><option key={k}>{k}</option>)}</select></label>
            <label>Title<input value={draft.title} onChange={e=>change({title:e.target.value})}/></label>
            <label>Markdown text<textarea rows={7} value={draft.text} onChange={e=>change({text:e.target.value})}/></label>
            {Object.keys(draft.details).length>0&&<><h3>Details</h3><Field value={draft.details} onChange={v=>change({details:v as Record<string,Json>})}/></>}
            <div className="toolbar"><button className="primary" onClick={()=>propose(command(draft.id?"edit":"add"))}>Preview element</button>{draft.id&&<button onClick={()=>propose(command("remove"))}>Preview deletion</button>}</div>
          </fieldset>{draft.id&&<details><summary>Canonical identity</summary><code>{n.id} / {draft.id} / {n.revision}</code></details>}</div>}
        </section>
        <section><h2>Direct imports</h2>{n.imports.map(e=><div className="toolbar spread" key={e.kind+e.target}><span>{e.kind} → {e.target}</span><button disabled={locked||dirty} onClick={()=>propose(command("unlink",e))}>Preview removal</button></div>)}
        {n.editable&&<div className="toolbar"><select aria-label="Relationship kind" value={edgeKind} onChange={e=>setEdgeKind(e.target.value as Edge["kind"])}><option>Parent</option><option>Reference</option></select><select aria-label="Import target" value={target} onChange={e=>setTarget(e.target.value)}><option value="">Choose target revision</option>{catalog.filter(x=>x.key!==selectedKey).map(x=><option key={x.key} value={x.key}>{x.title} · {x.revision}</option>)}</select><button disabled={!target||locked||dirty} onClick={()=>propose(command("link",{kind:edgeKind,target}))}>Preview link</button></div>}</section>
        </>}
        {preview&&<section className="preview"><h2>Preview · {preview.command.action}</h2><p>No file has been changed yet.</p>{preview.command.edge?<p>{preview.command.edge.kind} → {preview.command.edge.target}</p>:<div className="comparison">{[preview.result.before,preview.result.after].map((node,i)=>{const e=preview.command.action==="add"?(i?node.elements.at(-1):undefined):node.elements.find(x=>x.id===preview.command.element_id);return <div key={i}><h3>{i?"After":"Before"}</h3><b>{e?.title??"—"}</b><pre>{e?.text??""}</pre>{e&&<small>#{e.number} · {e.kind}</small>}</div>;})}</div>}<details><summary>Full structured before / after</summary><pre>{JSON.stringify(preview.result,null,2)}</pre></details><div className="toolbar"><button className="primary" disabled={busy} onClick={apply}>Apply to YAML</button><button onClick={()=>setPreview(null)}>Cancel preview</button></div></section>}
      </article>
    </main>
  </>;
}
createRoot(document.getElementById("root")!).render(<App/>);
