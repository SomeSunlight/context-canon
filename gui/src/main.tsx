import {EditorHelp,EditorActions} from "./editor-tools";
import {RuleClipboard} from "./clipboard";
import {Access,Sources} from "./sources";
import React, { useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { Alert, Dropdown, Button, Checkbox, ConfigProvider, Empty, Input, Modal, Segmented, Select, Spin, Tag, Tree, Tooltip } from "antd";
import type { TreeDataNode } from "antd";
import { query, request, downloadDocument, editRule, editExplanation } from "./api";
import { SafeMarkdown } from "./markdown";
import { TopicEditor } from "./topic-editor";
import { Changes } from "./changes";
import { Work } from "./work";
import { Knowledge } from "./knowledge";
import type { TopicDraft, ReferenceCopy } from "./topic-editor";
import type { Coverage, Edge, Node, Query, Response, Link, RuleFields, RuleEditResult } from "./api";
import "./style.css";

const roles: Record<string,string> = {
  current: "Context", local: "Local", inherited: "Inherited",
  "accepted-parent": "Accepted Parent", "accepted-reference": "Accepted Reference",
  explanation: "Explanations (non-normative)", resource: "Resources", exception: "Exceptions", removed: "Removed rules",
  "unresolved-navigation": "Unresolved target", "package-file": "Additional package files",
};
const roleName = (r: string) => roles[r] ?? r;
const short = (r: string | null) => r?.slice(0, 12) ?? "unknown";
const errorText = (e: unknown) => e instanceof Error ? e.message : String(e);
const text = (v: unknown) => typeof v === "string" ? v : "";
const field = (v: unknown) => typeof v === "object" && v !== null ? v as Record<string, unknown> : {};
const title = (n: Node) => n.label + " · " + roleName(n.role);

function readRoute(): string | null {
  const route = location.hash;
  if (!route.startsWith("#/object/")) return null;
  try { return decodeURIComponent(route.slice(9)); } catch { return null; }
}
function route(address: string | null) {
  location.hash = address ? "/object/" + encodeURIComponent(address) : "/library";
}
function useRoute() {
  const [address, setAddress] = useState(readRoute);
  useEffect(() => {
    const listener = () => setAddress(readRoute());
    window.addEventListener("hashchange", listener);
    return () => window.removeEventListener("hashchange", listener);
  }, []);
  return address;
}

function useQuery(spec: Query | null) {
  const key = JSON.stringify(spec);
  const [state, setState] = useState<{key:string; data?:Response; error?:string}>({key:""});
  useEffect(() => {
    if (key === "null") return;
    const controller = new AbortController();
    query(JSON.parse(key) as Query, controller.signal).then(data => {
      if (!controller.signal.aborted) setState({key, data});
    }).catch(e => {
      if (!controller.signal.aborted) setState({key, error:errorText(e)});
    });
    return () => controller.abort();
  }, [key]);
  return state.key === key ? state : {key};
}

function CoverageLine({coverage}: {coverage:Coverage[]}) {
  const unknown = coverage.filter(c => c.availability !== "known");
  return <div className="coverage">
    <span>{coverage.filter(c => c.availability === "known").length} observed scope(s)</span>
    {unknown.length > 0 && <Tooltip title={unknown.map(c => c.scope + ": " + c.reason).join("\n")}>
      <span className="warning"> · {unknown.length} unavailable / unknown</span>
    </Tooltip>}
    <span className="muted"> · Explicit observation, not global coverage</span>
  </div>;
}

function personalKey(node:Node){
  return JSON.stringify([node.scope,node.object,node.locator]);
}

function restoreSelection(data:Response):string[]{
  const defaults=data.coverage.map(c=>c.scope);
  if(!data.registry_key||!data.registration_keys)return defaults;
  try{
    const raw=localStorage.getItem("contextcanon-library:"+data.registry_key);
    if(raw===null)return defaults;
    const saved=JSON.parse(raw);
    if(!Array.isArray(saved))return [];
    const ids=new Set(saved.filter((x:unknown)=>typeof x==="string"));
    return defaults.filter(scope=>ids.has(data.registration_keys![scope]));
  }catch{return [];}
}
function rememberSelection(data:Response,loaded:string[]){
  if(!data.registry_key||!data.registration_keys)return;
  try{localStorage.setItem("contextcanon-library:"+data.registry_key,JSON.stringify(loaded.map(s=>data.registration_keys![s]).filter(Boolean)));}
  catch{/* Personal persistence is optional; selection still works in this session. */}
}
function Library({data, loaded, setLoaded, open}: {
  data:Response; loaded:string[]; setLoaded:(values:string[])=>void; open:(n:Node)=>void;
}) {
  const [filter, setFilter] = useState("");
  const match = (n:Node) => (n.label + " " + n.locator + " " + n.scope).toLowerCase().includes(filter.toLowerCase());
  return <main className="library">
    <div className="eyebrow">Workspace</div>
    <h1>Library</h1>
    <p className="intro">Choose the Contexts you want to work with. Loading a workspace changes your view, not its imports or accepted knowledge.</p>
    <Input.Search aria-label="Filter Library" placeholder="Find a Context or repository" allowClear
      value={filter} onChange={e=>setFilter(e.target.value)} />
    <div className="section-heading"><h2>Authorized workspaces</h2><div><Button size="small" onClick={()=>setLoaded(data.coverage.map(c=>c.scope))}>Select all</Button> <Button size="small" onClick={()=>setLoaded([])}>Clear selection</Button> <span className="muted" role="status">{loaded.length} selected</span></div></div>
    {data.coverage.map(c => {
      const nodes = (data.nodes ?? []).filter(n=>n.scope===c.scope && match(n));
      if (filter && !nodes.length && !c.scope.toLowerCase().includes(filter.toLowerCase())) return null;
      const enabled = loaded.includes(c.scope);
      return <section className="workspace" key={c.scope}>
        <header className="workspace-head">
          <Checkbox checked={enabled} onChange={e=>setLoaded(e.target.checked ? [...loaded,c.scope].sort() : loaded.filter(s=>s!==c.scope))}>
            <strong>{c.scope}</strong>
          </Checkbox>
          <Tag color={c.availability==="known"?"default":"warning"}>{c.availability==="known"?"Observed":c.availability}</Tag>
          <span className="muted">{nodes.length} Contexts</span>
        </header>
        {c.reason && <Alert type="warning" message={c.reason} showIcon/>}
        {nodes.map(n=><button key={n.address} className="library-node" disabled={!enabled} onClick={()=>open(n)}>
          <span className="node-glyph" aria-hidden="true">▤</span><span className="node-name"><strong>{n.label}</strong>
          <small>{n.locator} <span>· {short(n.revision)}</span></small></span><span aria-hidden="true">›</span>
        </button>)}
      </section>;
    })}
    <p className="muted">Personal selection is remembered in this browser for this registry. Manage explicit registrations with <code>contextcanon library</code>; restart the local session after changing the manifest. Discovery does not adopt or activate sources.</p>
  </main>;
}

type Position="before"|"after";
const TreeActions=React.createContext<{
  library:Response;drag:React.MutableRefObject<Node|undefined>;busy:boolean;
  read:(name:string,rows:Node[])=>void;
  action:(key:string,n:Node)=>void;
  move:(direction:Position,node:Node,anchor:Node)=>void;
}|null>(null);

function readableId(n:Node){
  if(!["rule","topic","context"].includes(n.kind))return "";
  // Rule and Topic aliases start with the original ID and origin-name#ID.
  // Only additional declared addresses may stand in for generated IDs.
  if(n.kind!=="context"){
    const local=n.aliases.slice(2).find(a=>/^#[1-9][0-9]*$/.test(a));
    if(local&&n.role==="local")return local;
    const addresses=n.aliases.slice(2).filter(a=>/^[A-Za-z0-9_-]*#[0-9]+$/.test(a));
    if(addresses.length===1)return addresses[0];
  }
  const id=n.aliases[0]??"";
  return /^(?:[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}|(?:ONB|RULE|TOPIC|RESOURCE)-[0-9a-f]{12})$/i.test(id)?"":id;
}

function TreeItem({node:n}:{node:Node}){
  const actions=React.useContext(TreeActions)!;
  const meta=actions.library.tree_metadata?.[n.address];
  const status=meta?.comparison;
  const hint=status==="unknown"
    ?"No matching source is available in this project to check for updates. You can keep reading without upgrading."
    :status?"Compared with the source loaded in this project. Refresh to check again.":"";
  const id=readableId(n);
  const draggable=!actions.busy&&n.kind==="rule"&&n.role==="local"&&!!actions.library.editable_scopes?.includes(n.scope);
  function position(event:React.DragEvent<HTMLSpanElement>):Position|undefined{
    const from=actions.drag.current;
    if(!draggable||!from||from.address===n.address||from.owner_occurrence!==n.owner_occurrence)return;
    const box=event.currentTarget.getBoundingClientRect();
    return event.clientY<box.top+box.height/2?"before":"after";
  }
  const menu={items:[{key:"open",label:"Open"},{key:"usage",label:"Find usages"},
    {key:"copy",label:"Copy reference"},...(meta?.original?[{key:"origin",label:"Open current source"}]:[]),
    ...(n.role==="local"?[{key:"edit",label:"Edit "+n.kind},{key:"add",label:"Add Rule here"}]:[])],
    onClick:({key}:{key:string})=>actions.action(key,n)};
  return <Dropdown menu={menu} trigger={["contextMenu"]}><span className="tree-item" draggable={draggable}
    title={draggable?"Drag above or below another local Rule in this Node":undefined}
    onDragStart={e=>{
      if(!draggable)return;
      actions.drag.current=n;
      e.dataTransfer.effectAllowed="move";
      e.dataTransfer.setData("application/x-contextcanon-rule","move");
    }}
    onDragEnd={()=>{actions.drag.current=undefined;}}
    onDragOver={e=>{
      const side=position(e);
      if(side){e.preventDefault();e.dataTransfer.dropEffect="move";e.currentTarget.dataset.drop=side;}
    }}
    onDragLeave={e=>{delete e.currentTarget.dataset.drop;}}
    onDrop={e=>{
      e.preventDefault();delete e.currentTarget.dataset.drop;
      const side=position(e),from=actions.drag.current;
      actions.drag.current=undefined;
      if(side&&from)actions.move(side,from,n);
    }}>
    <span className="kind-glyph" title={n.kind==="rule"?"Rule · what must be done":n.kind==="topic"?"Topic · when to read more":"Context · accepted version"}>{draggable?"⠿ §":n.kind==="rule"?"§":n.kind==="topic"?"◈":n.kind==="context"?"▤":"·"}</span>
    <span>{n.label}{meta&&(id||status||n.role==="inherited")&&<small className="node-id" title={hint||undefined}>{n.role==="inherited"?(meta.origin??"Inherited")+" · ":""}{id}
      {status&&<span className={"comparison "+status} title={hint}>
        {status==="match"?"✓ Matches local origin":status==="different"?"△ Differs from local origin":"ⓘ"}
      </span>}
    </small>}</span>{n.availability!=="known"&&<span className="warning"> ?</span>}
    <Dropdown menu={menu} trigger={["click"]}><button className="item-menu" title="Entry actions" aria-label={"Actions for "+n.label} onClick={e=>e.stopPropagation()}>⋯</button></Dropdown>
  </span></Dropdown>;
}

function treeData(nodes:Node[],contexts:Node[],meta:Response["tree_metadata"]):TreeDataNode[]{
  const owners=new Map<string,Node[]>();
  for(const n of nodes){
    const key=n.owner_occurrence??n.address;
    const entries=owners.get(key)??[];
    if(n.address!==key)entries.push(n);
    owners.set(key,entries);
  }
  return [...owners].map(([key,entries])=>{
    const context=contexts.find(c=>c.address===key);
    const sections:TreeDataNode[]=[];
    for(const [label,kind] of [["Parents","accepted-parent"],["Referenced Contexts","accepted-reference"],["Rules","rule"],["Topics","topic"]]){
      const rows=entries.filter(n=>n.kind===kind||n.role===kind);
      if(!rows.length)continue;
      const groups=new Map<string,Node[]>();
      for(const row of rows){
        const group=meta?.[row.address]?.group??"";
        groups.set(group,[...(groups.get(group)??[]),row]);
      }
      const children:TreeDataNode[]=[];
      for(const [group,items] of groups){
        const leaves=items.map(n=>({key:n.address,title:<TreeItem node={n}/>}));
        if(group)children.push({key:JSON.stringify([key,kind,group]),selectable:false,
          title:<GroupTitle name={group} rows={items}/>,children:leaves});
        else children.push(...leaves);
      }
      sections.push({key:key+":"+kind,selectable:false,className:"role-group",
        title:<GroupTitle name={label} rows={rows}/>,children});
    }
    return {key,title:<strong>{context?.label??"Context"}</strong>,children:sections};
  });
}

function ReadingEntry({node,observation,open}:{node:Node;observation:string;open:()=>void}){
  const result=useQuery({operation:"detail",observation,loaded:[node.scope],address:node.address});
  const d=result.data?.detail;
  return <section><Button type="link" onClick={open}>{node.label}</Button> {readableId(node)} · {text(d?.origin_node_name)||node.scope}
    {result.error?<Alert type="warning" message={result.error}/>:!d?<Spin size="small"/>:
      <SafeMarkdown source={text(d.statement)||text(d.condition)}/>}</section>;
}

function GroupTitle({name,rows}:{name:string;rows:Node[]}){
  const actions=React.useContext(TreeActions)!;
  const changed=rows.filter(n=>actions.library.tree_metadata?.[n.address]?.comparison==="different");
  return <span><button className="group-title" title="Read this group together" onClick={e=>{
    e.stopPropagation();actions.read(name,rows);
  }}>{name} ({rows.length})</button>
  {!!changed.length&&<button className="group-title warning" title="Show differences from local sources" onClick={()=>actions.read(name,changed)}>△ {changed.length}</button>}</span>;
}
// Each root owns its own page. A large first project cannot hide its siblings.
function WorkspaceBranch({root,origin,observation,active,address,kinds,open,reveal}:{
  root:Node;origin:string;observation:string;active:boolean;address:string;kinds:string[];open:(node:Node)=>void;reveal:number;
}){
  const actions=React.useContext(TreeActions)!;
  const [expanded,setExpanded]=useState(active);
  const [manualPage,setManualPage]=useState(-1);
  const [offset,setOffset]=useState(0);
  useEffect(()=>{if(active)setExpanded(true);},[active,reveal]);
  const page=useQuery(expanded?{operation:"nodes",observation,loaded:[root.scope],current:root.address,
    tree:true,effective_tree:true,...(origin?{roles:[origin]}:{}),offset,limit:100,...(kinds.length?{kinds}:{}),...(active&&reveal&&manualPage!==reveal?{address}:{} )}:null);
  const rows=page.data?.nodes??[];
  const groups=treeData([root,...rows.filter(n=>n.address!==root.address)],[root],actions.library.tree_metadata)[0]?.children??[];
  const info=page.data?.page;
  return <section className={"workspace-branch"+(active?" active":"")}>
    <div className="branch-head">
      <Button type="text" size="small" aria-label={(expanded?"Collapse ":"Expand ")+root.label}
        aria-expanded={expanded} onClick={()=>setExpanded(!expanded)}>{expanded?"▾":"▸"}</Button>
      <button className="branch-name" onClick={()=>{setExpanded(true);open(root);}}>
        {root.label}<small>{[root.scope.split(" · ")[0],readableId(root)].filter(Boolean).join(" · ")}</small>
      </button>
    </div>
    {expanded&&(page.error?<Alert type="warning" message={page.error}/>:!page.data?<Spin size="small"/>:<>
      {groups.length?<Tree treeData={groups} key={String(info?.offset)+":"+reveal}
        defaultExpandAll
        selectedKeys={[address]} onSelect={keys=>{const n=rows.find(row=>row.address===keys[0]);if(n)open(n);}}/>:<Empty description="No matching items"/>}
      {info&&(info.has_more||info.offset>0)&&<div className="pagination">
        <Button size="small" disabled={!info.offset} onClick={()=>{setManualPage(reveal);setOffset(info.offset-100);}}>Previous</Button>
        {info.offset+1}–{info.offset+rows.length}
        <Button size="small" disabled={!info.has_more} onClick={()=>{setManualPage(reveal);setOffset(info.offset+100);}}>Next</Button>
      </div>}
    </>)}
  </section>;
}

function NodeRows({nodes, open}: {nodes:Node[];open:(n:Node)=>void}) {
  if(!nodes.length) return <Empty description="No matching observed objects"/>;
  return <div className="rows">{nodes.map(n=><button className="result-row" key={n.address} onClick={()=>open(n)}>
    <span><strong>{n.label}</strong><small>{readableId(n)&&readableId(n)+" · "}{n.scope} · {n.kind} · {roleName(n.role)}</small></span>
    <span className="muted revision">{short(n.revision)}</span>
  </button>)}</div>;
}

function EdgeRows({edges, open}: {edges:Edge[];open:(address:string)=>void}) {
  if(!edges.length) return <Empty description="No matching observed relationships"/>;
  return <div className="rows">{edges.map(e=><div key={e.address} className="edge-row">
    <Tag>{e.kind}</Tag><span className="muted">{e.scope}</span>
    <div className="endpoints"><Button type="link" onClick={()=>open(e.source)}>Source</Button><span>→</span>
      <Button type="link" onClick={()=>open(e.target)}>Target</Button></div>
    <small className="address">{e.source}</small><small className="address">{e.target}</small>
    {e.binding && <small>{e.kind==="explains"?"Explanation basis: "+short(e.binding.source_revision):"Accepted target revision: "+short(e.binding.target_revision)}</small>}
  </div>)}</div>;
}

function ExactContent({spec, isContext, navigate}: {spec:Query;isContext:boolean;navigate:(node:Node)=>void}) {
  const result=useQuery({...spec,operation:"document"});
  const [raw,setRaw]=useState(false);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const [linkBusy,setLinkBusy]=useState(false);
  const [linkNotice,setLinkNotice]=useState("");
  const [fragmentTarget,setFragmentTarget]=useState<{node:Node;fragment:string}>();
  const activeLink=useRef<AbortController|null>(null);
  useEffect(()=>()=>activeLink.current?.abort(),[spec.observation,spec.address]);
  const doc=result.data?.document;
  if(result.error)return <Alert type="warning" message={result.error}/>;
  if(!doc)return <div className="initial"><Spin/><p>Loading observed document…</p></div>;
  if(doc.status!=="available")return <Alert type="warning" message="Exact document bytes are unavailable in this observation"/>;
  const save=async()=>{
    setBusy(true);setError("");
    try{await downloadDocument(spec,doc.name??"document");}catch(e){setError(errorText(e));}
    finally{setBusy(false);}
  };
  const follow=async(href:string)=>{
    activeLink.current?.abort();
    const controller=new AbortController();
    activeLink.current=controller;
    setLinkBusy(true);setLinkNotice("");setFragmentTarget(undefined);
    try{
      const data=await query({...spec,operation:"resolve-link",text:href},controller.signal);
      if(controller.signal.aborted)return;
      const resolved=data.resolution;
      if(resolved?.status==="resolved"&&resolved.target){
        if(resolved.fragment){
          // Do not claim a section has been located. Explicitly offer the
          // exact document when heading-fragment resolution is unavailable.
          setFragmentTarget({node:resolved.target,fragment:resolved.fragment});
          setLinkNotice("Document found. Section anchors are not resolved in this viewer yet.");
        }else navigate(resolved.target);
      }else setLinkNotice("Link not opened: "+(resolved?.status??"unavailable")+". No other package or live file was consulted.");
    }catch(e){if(!controller.signal.aborted)setLinkNotice(errorText(e));}
    finally{if(!controller.signal.aborted)setLinkBusy(false);}
  };
  return <section className="exact-content">
    <div className="content-actions"><Button size="small" loading={busy} onClick={()=>void save()}>
      {isContext?"Export CONTEXT.md":"Download original"}</Button>
      {doc.text!==null&&<Button size="small" onClick={()=>setRaw(!raw)}>{raw?"Rendered":"Source"}</Button>}
      <span className="muted">{doc.revision?.size.toLocaleString()} bytes · {short(doc.revision?.sha256??null)}</span></div>
    {error&&<Alert type="error" message={error}/>}
    {linkBusy&&<p role="status" className="muted">Resolving exact package link…</p>}
    {linkNotice&&<Alert type="info" showIcon message={linkNotice} description={fragmentTarget&&<Button onClick={()=>navigate(fragmentTarget.node)}>Open document (without section jump)</Button>}/>}
    {doc.text==null?<p className="muted">Binary or large document; exact bytes can be downloaded.</p>:
      raw||doc.format!=="markdown"?<pre className="source-view">{doc.text}</pre>:<SafeMarkdown source={doc.text} onNavigate={href=>void follow(href)} busy={linkBusy}/>}
    <details className="technical"><summary>Exact file carrier and path</summary><p className="address">{doc.carrier}</p><p className="address">{doc.package_path}</p></details>
    <p className="muted">Relative links are resolved only in this exact package. External links and section-only anchors remain inactive.</p>
  </section>;
}
function DirectLinks({spec, open, topic}: {spec:Query;open:(n:Node)=>void;topic:boolean}) {
  const [offset,setOffset]=useState(0);
  const state=useQuery({...spec,operation:"links",kinds:topic?["requires","optional"]:["parent","reference"],offset,limit:100});
  const rows=(state.data?.links??[]).filter(l=>topic?["requires","optional"].includes(l.edge.kind):["parent","reference"].includes(l.edge.kind));
  if(state.error)return <Alert type="warning" message={state.error}/>;
  if(!state.data)return <Spin size="small"/>;
  return <div className="direct-links">
    {rows.map(l=><div className="topic-target" key={l.edge.address}>
      <Tag>{l.edge.kind}</Tag>
      <button className="document-link" onClick={()=>open(l.target)}>{l.target.label}</button>
      {!l.in_scope&&<span className="muted"> · another Context</span>}
      {l.target.availability!=="known"&&<span className="warning"> · exact revision unknown</span>}
      {l.declaration&&<><div className="muted address">{text(l.declaration.locator)}</div>
        {text(l.declaration.why)&&<SafeMarkdown source={text(l.declaration.why)}/>}</>}
    </div>)}
    {!rows.length&&<p className="muted">No observed relationships on this page.</p>}
    {state.data.page&&(offset>0||state.data.page.has_more)&&<div className="pagination">
      <Button size="small" disabled={!offset} onClick={()=>setOffset(Math.max(0,offset-100))}>Previous</Button>
      <Button size="small" disabled={!state.data?.page?.has_more} onClick={()=>setOffset(offset+100)}>Next</Button></div>}
  </div>;
}
function AgentPreview({spec}: {spec:Query}) {
  const result=useQuery({...spec,operation:"context-preview"});
  const [raw,setRaw]=useState(false);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const preview=result.data?.preview;
  if(result.error)return <Alert type="warning" message={result.error}/>;
  if(!preview)return <div className="initial" role="status"><Spin/><p>Preparing the effective Context…</p></div>;
  const save=async()=>{
    setBusy(true);setError("");
    try{await downloadDocument(spec,preview.name,"download-preview");}
    catch(e){setError(errorText(e));}
    finally{setBusy(false);}
  };
  return <section className="agent-preview">
    <p className="muted">Read-only preview of the default <code>contextcanon context</code> output for this observation. Topic details and Resources are requested separately.</p>
    <div className="content-actions">
      <Button size="small" loading={busy} onClick={()=>void save()}>Download agent Markdown</Button>
      {preview.text!==null&&<Button size="small" onClick={()=>setRaw(!raw)}>{raw?"Rendered":"Source"}</Button>}
      <span className="muted">{preview.revision.size.toLocaleString()} bytes · {short(preview.revision.sha256)}</span>
    </div>
    {error&&<Alert type="error" message={error}/>}
    {preview.text===null?<Alert type="info" message="Preview exceeds the inline limit. Download the complete output."/>:
      raw?<pre className="source-view">{preview.text}</pre>:<SafeMarkdown source={preview.text}/>}
  </section>;
}
function OfficialContext({spec,navigate,current}: {spec:Query;navigate:(node:Node)=>void;current:boolean}) {
  const [expanded,setExpanded]=useState(false);
  const [legacy,setLegacy]=useState(false);
  return <details className="official" onToggle={event=>setExpanded(event.currentTarget.open)}>
    <summary>{current?"Official Context · LLM preview":"Official Context · exact accepted package"}</summary>
    {expanded&&(current?<><AgentPreview spec={spec}/>
      <details className="technical legacy-preview" onToggle={event=>setLegacy(event.currentTarget.open)}>
        <summary>Exact legacy package · compatibility and provenance</summary>
        {legacy&&<ExactContent spec={spec} isContext navigate={navigate}/>}
      </details></>:<ExactContent spec={spec} isContext navigate={navigate}/>)}
  </details>;
}
type RuleDraft={spec:Query;node:Node;original:RuleFields;create?:boolean};
function RuleEditor({draft,close,saved}: {draft:RuleDraft;close:()=>void;saved:(result:RuleEditResult)=>void}) {
  const [fields,setFields]=useState(draft.original);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const [discard,setDiscard]=useState(false);
  const [uncertain,setUncertain]=useState(false);
  const dirty=Object.keys(fields).some(k=>fields[k as keyof RuleFields]!==draft.original[k as keyof RuleFields]);
  const valid=Object.values(fields).every(v=>v.trim().length>0);
  useEffect(()=>{
    const warn=(e:BeforeUnloadEvent)=>{if(dirty||busy){e.preventDefault();e.returnValue="";}};
    window.addEventListener("beforeunload",warn);
    return ()=>window.removeEventListener("beforeunload",warn);
  },[dirty,busy]);
  const change=(k:keyof RuleFields,v:string)=>{setFields(previous=>({...previous,[k]:v}));setDiscard(false);};
  const save=async()=>{
    setBusy(true);setError("");setDiscard(false);
    try{saved(await editRule(draft.spec,fields,draft.create));}
    catch(e){const msg=errorText(e);setError(msg);if(msg.startsWith("Save not confirmed"))setUncertain(true);}
    finally{setBusy(false);}
  };
  const cancel=()=>discard?setDiscard(false):dirty?setDiscard(true):close();
  return <Modal open title={draft.create?"Create local Rule":"Edit local Rule"} width={780}
    styles={{body:{maxHeight:"65vh",overflowY:"auto",paddingRight:8}}}
    maskClosable={false} onCancel={cancel} keyboard={!busy} closable={false}
    footer={<EditorActions busy={busy} valid={dirty&&valid&&!uncertain} discard={discard} cancel={cancel}
      resume={()=>setDiscard(false)} close={close} save={save} label={draft.create?"Create Rule":"Save Rule"} />}>
    <p className="muted">{draft.node.scope} · {draft.node.label} · {dirty?"Unsaved changes":"Local Rule"}</p>
    <EditorHelp />
    {error&&<Alert type="error" showIcon message={error} description="Your draft is retained. Copy it before discarding or refreshing."/>}
    <div className="rule-editor">
      <label htmlFor="rule-title">Title</label><Input id="rule-title" autoFocus value={fields.title} maxLength={1000} disabled={busy} onChange={e=>change("title",e.target.value)}/>
      <label htmlFor="rule-group">Group</label><Input id="rule-group" placeholder="For example, Code review" value={fields.group} maxLength={1000} disabled={busy} onChange={e=>change("group",e.target.value)}/>
      <label htmlFor="rule-statement">Rule statement · normative</label><Input.TextArea id="rule-statement" value={fields.statement} maxLength={16000} autoSize={{minRows:4,maxRows:12}} disabled={busy} onChange={e=>change("statement",e.target.value)}/>
      <label htmlFor="rule-why">Why · rationale</label><Input.TextArea id="rule-why" value={fields.why} maxLength={16000} autoSize={{minRows:3,maxRows:10}} disabled={busy} onChange={e=>change("why",e.target.value)}/>
    </div>
    {busy&&<p role="status" className="muted">Validating the complete typed workspace, saving exact authority and refreshing…</p>}
  </Modal>;
}
type ExplanationDraft={spec:Query;original:string;stale:boolean};
function ExplanationPanel({spec,editable,edit}:{spec:Query;editable:boolean;edit:(draft:ExplanationDraft)=>void}){
  const [expanded,setExpanded]=useState(false);
  const result=useQuery(expanded?{...spec,operation:"rule-explanation"}:null);
  const e=result.data?.explanation;
  return <details className="technical" onToggle={event=>setExpanded(event.currentTarget.open)}>
    <summary>ⓘ Explanation (non-normative)</summary>
    {expanded&&<section>
      {result.error?<Alert type="warning" message={result.error}/>:!e?<Spin size="small"/>:<>
        {e.status==="stale"&&<Alert type="warning" message="Explanation belongs to an earlier Rule revision; review before relying on it."/>}
        {e.detail?<><SafeMarkdown source={e.detail.text}/><small className="muted">Rule revision: {short(e.detail.rule_revision)}</small></>:<p className="muted">{e.status==="unavailable"?"No exact annotation observed for this accepted or inherited Rule.":"No local Explanation authored."}</p>}
        {editable&&<div><Button onClick={()=>edit({spec,original:e.detail?.text??"",stale:e.status==="stale"})}>{e.detail?"Edit Explanation":"Add Explanation"}</Button></div>}
      </>}
    </section>}
  </details>;
}
function ExplanationEditor({draft,close,saved}:{draft:ExplanationDraft;close:()=>void;saved:(result:RuleEditResult)=>void}){
  const [value,setValue]=useState(draft.original);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const [remove,setRemove]=useState(false);
  const [discard,setDiscard]=useState(false);
  const changed=value!==draft.original||remove;
  useEffect(()=>{
    if(!changed)return;
    const guard=(event:BeforeUnloadEvent)=>{event.preventDefault();event.returnValue="";};
    window.addEventListener("beforeunload",guard);
    return ()=>window.removeEventListener("beforeunload",guard);
  },[changed]);
  async function save(){
    setBusy(true);setError("");
    try{saved(await editExplanation(draft.spec,remove?null:value));}
    catch(e){setError(errorText(e));}
    finally{setBusy(false);}
  }
  return <Modal title="Non-normative Explanation" open onCancel={()=>changed?setDiscard(true):close()} maskClosable={false} closable={!busy} keyboard={!busy}
    footer={[<Button key="cancel" disabled={busy} onClick={()=>changed?setDiscard(true):close()}>Cancel</Button>,<Button key="save" type="primary" loading={busy} disabled={discard||(!remove&&(!value.trim()||(!changed&&!draft.stale)))} onClick={()=>void save()}>{remove?"Remove Explanation":draft.stale?"Save for current Rule revision":"Save Explanation"}</Button>]}>
    <p>Optional guidance or example, separate from the normative Rule and Why. Saving explicitly binds it to the observed Rule revision. It is not included in the default agent Context or accepted package.</p>
    <label>Explanation<Input.TextArea aria-label="Explanation" rows={6} maxLength={16000} value={value} disabled={busy||remove} onChange={e=>setValue(e.target.value)}/></label>
    {draft.original&&<Checkbox checked={remove} disabled={busy} onChange={e=>setRemove(e.target.checked)}>Remove this Explanation</Checkbox>}
    {error&&<Alert type="error" message={error}/>}
    {discard&&<Alert type="warning" message="Discard unsaved Explanation?" action={<><Button onClick={()=>setDiscard(false)}>Keep editing</Button><Button danger onClick={close}>Discard</Button></>}/>}
  </Modal>;
}
function Document({owner, result, error, pending, all, open, spec, navigate, editable, edit, editTopic, editExplanationDraft}: {
  owner?:Node; result?:Response; error?:string; pending:boolean; all:()=>void; open:(address:string)=>void; spec:Query|null; navigate:(node:Node)=>void; editable:boolean; edit:(draft:RuleDraft)=>void; editTopic:(draft:TopicDraft)=>void; editExplanationDraft:(draft:ExplanationDraft)=>void;
}) {
  if(error) return <main className="document"><Alert type="warning" message="Exact object not available in this view" description={error} showIcon/>
    <Button className="spaced" onClick={all}>Show all loaded Contexts</Button></main>;
  if(pending) return <main className="document"><Spin tip="Loading exact object..."><div className="loading-pad"/></Spin></main>;
  const n = result?.node, d = result?.detail;
  if(!n||!d) return <main className="document"><Empty description="Select an observed object"/></main>;
  const meta = field(d.node);
  return <main id="object-document" tabIndex={-1} className="document" aria-label="Object document">
    <div className="eyebrow">{n.scope} / {n.kind} / {roleName(n.role)}</div>
    <h1>{n.label}</h1>
    <div className="meta">{readableId(n)&&<code>{readableId(n)}</code>}<Tag>{roleName(n.role)}</Tag>
      {n.availability!=="known"&&<Tag color="warning">{n.availability}</Tag>}
      {text(meta.version)&&<span>Version {text(meta.version)}</span>}
      </div>
    {n.role==="inherited"&&<p className="subtle">Inherited from an accepted version. Edit the source to propose a change.</p>}
    {n.role.startsWith("accepted-")&&<p className="subtle">Exact accepted package occurrence, not necessarily the current provider.</p>}
    {n.kind==="rule"&&<>
      {editable&&spec&&n.role==="local"&&<Button onClick={()=>edit({spec,node:n,original:{title:text(d.title),statement:text(d.statement),why:text(d.why),group:text(d.group)}})}>Edit Rule</Button>}
      {editable&&spec&&n.role==="local"&&owner&&owner.address===n.owner_occurrence&&
        <Button onClick={()=>edit({spec:{...spec,address:owner.address},node:owner,create:true,
          original:{title:"",statement:"",why:"",group:text(d.group)}})}>Add Rule</Button>}
      {editable&&spec&&n.role==="local"&&owner&&owner.address===n.owner_occurrence&&
        <Button title="Create a separate reading Topic for this Rule" onClick={()=>editTopic({
          spec:{...spec,address:owner.address},node:owner,create:true,
          reading:{title:"Reading for "+n.label,condition:"When applying Rule "+(readableId(n)||n.label)+".",group:text(d.group)}
        })}>Add reading Topic</Button>}
      <section><h2>Rule</h2><div className="statement"><SafeMarkdown source={text(d.statement)}/></div></section>
      <section><h2>Why</h2><SafeMarkdown source={text(d.why)}/></section>
      <div className="muted">Origin: {text(d.origin_node_name)}{text(d.group)&&" · "+text(d.group)}</div>
      {spec&&n.role!=="removed"&&<ExplanationPanel key={n.address+spec.observation} spec={spec} editable={editable&&n.role==="local"} edit={editExplanationDraft}/>}
    </>}
    {n.kind==="explanation"&&<>
      <p className="muted">Non-normative · Rule revision: {text(d.rule_revision)}</p>
      {d.stale===true&&<Alert type="warning" message="Earlier Rule revision"/>}
      <SafeMarkdown source={text(d.text)}/><Button onClick={()=>open(text(d.rule_address))}>Inspect Rule</Button>
    </>}
    {n.kind==="topic"&&<>
      {editable&&spec&&n.role==="local"&&<Button onClick={()=>editTopic({spec,node:n,create:false})}>Edit Topic</Button>}
      <section><h2>When to use</h2><SafeMarkdown source={text(d.condition)}/></section>
      <section><h2>References</h2>{spec&&<DirectLinks key={n.address} spec={spec} open={navigate} topic/>}</section>
    </>}
    {n.kind==="context"&&<>
      {editable&&spec&&n.role==="current"&&<div className="author-actions"><Button onClick={()=>edit({spec,node:n,create:true,original:{title:"",statement:"",why:"",group:""}})}>Add Rule</Button><Button onClick={()=>editTopic({spec,node:n,create:true})}>Add Topic</Button></div>}
      {["overview","state","plan"].map(k=>text(d[k])&&<section key={k}><h2>{k[0].toUpperCase()+k.slice(1)}</h2><SafeMarkdown source={text(d[k])}/></section>)}
      {spec&&n.role==="current"&&<section><h2>Imports</h2><DirectLinks key={n.address} spec={spec} open={navigate} topic={false}/></section>}
      {spec&&n.availability==="known"&&<OfficialContext key={n.address+spec.observation} spec={spec} navigate={navigate} current={n.role==="current"}/>}
      {n.role==="current"&& !text(d.overview) && <p className="muted">No authored overview. Use the tree to inspect knowledge and imports.</p>}
    </>}
    {(n.kind.startsWith("resource")||n.kind==="package-file")&&<section><h2>{n.kind==="package-file"?"Package file":"Resource"}</h2><p className="address">{n.locator}</p><p>{n.kind==="package-file"?"File carried by the exact observed package; not an authored Topic Resource.":d.registered?"Registered identity":"Provisional path identity"}</p>
      {spec&&<ExactContent key={n.address+spec.observation} spec={spec} isContext={false} navigate={navigate}/>}</section>}
    {n.availability!=="known"&&<Alert type="warning" message={text(d.reason)||"Exact revision is not observed"}/>}
    {n.owner_occurrence&&<Button type="link" onClick={()=>open(n.owner_occurrence!)}>Owning Context</Button>}
    <details className="technical"><summary>Technical details · exact identity and provenance</summary>
      <dl>{(text(meta.id)||text(d.id))&&<><dt>Original ID</dt><dd>{text(meta.id)||text(d.id)}</dd></>}<dt>Occurrence</dt><dd className="address">{n.address}</dd><dt>Logical identity</dt><dd className="address">{n.object}</dd>
        <dt>Locator</dt><dd>{n.locator??"—"}</dd><dt>Revision</dt><dd className="address">{n.revision??"unknown"}</dd></dl>
      <pre>{JSON.stringify(d,null,2)}</pre></details>
  </main>;
}

const widthKey="contextcanon.tree.width";
function initialWidth(){
  try{return Number(localStorage.getItem(widthKey))||0;}catch{return 0;}
}

function App() {
  const [treeWidth,setTreeWidth]=useState(initialWidth);
  function resizeTree(area:HTMLElement,value:number){
    const width=Math.round(Math.min(area.clientWidth-330,Math.max(260,value)));
    setTreeWidth(width);
    try{localStorage.setItem(widthKey,String(width));}catch{/* Private storage may be disabled. */}
  }
  const address=useRoute();
  const [showChanges,setShowChanges]=useState(location.hash==="#/changes");
  const [showWork,setShowWork]=useState(location.hash==="#/work");
  const [showKnowledge,setShowKnowledge]=useState(location.hash==="#/knowledge");
  useEffect(()=>{const listener=()=>{setShowChanges(location.hash==="#/changes");setShowWork(location.hash==="#/work");setShowKnowledge(location.hash==="#/knowledge");};window.addEventListener("hashchange",listener);return()=>window.removeEventListener("hashchange",listener);},[]);
  const [library,setLibrary]=useState<Response>();
  const [draft,setDraft]=useState<RuleDraft>();
  const [copiedReferences,copyReferences]=useState<ReferenceCopy>();
  const [topicDraft,setTopicDraft]=useState<TopicDraft>();
  const [explanationDraft,setExplanationDraft]=useState<ExplanationDraft>();
  const [saveNotice,setSaveNotice]=useState<{message:string;warning:boolean}>();
  const [selected,setSelected]=useState<string[]>([]);
  const [loaded,setLoaded]=useState<string[]>([]);
  const [busy,setBusy]=useState(true);
  const [workEpoch,setWorkEpoch]=useState(0);
  const [failure,setFailure]=useState("");
  const [current,setCurrent]=useState<string>();
  const [scope,setScope]=useState<"all"|"current"|"selected">("all");
  const [view,setView]=useState<"knowledge"|"nodes"|"edges">("knowledge");
  const [search,setSearch]=useState("");
  const [term,setTerm]=useState("");
  const [kinds,setKinds]=useState<string[]>([]);
  const [offset,setOffset]=useState(0);
  const [moving,setMoving]=useState(false);
  const [revealBusy,setRevealBusy]=useState(false);
  const [revealError,setRevealError]=useState("");
  const [revealEpoch,setRevealEpoch]=useState(0);
  const [pageSize,setPageSize]=useState(100);
  const refresh=async(force=false)=>{
    setBusy(true);setFailure("");
    try {
      const data=await request(force?"refresh":"library",force?{}:undefined);
      setLibrary(data);
      if(data.sources){
        const valid=data.nodes??[];
        try {
          const saved=JSON.parse(localStorage.getItem("selection:"+data.registry_key)??"[]");
          setSelected(valid.filter(n=>Array.isArray(saved)&&(saved.includes(personalKey(n))||saved.includes(n.address))).map(n=>n.address));
          const last=localStorage.getItem("position:"+data.registry_key);
          const resume=valid.find(n=>personalKey(n)===last||n.address===last);
          if(!force&&!address&&resume){setCurrent(resume.address);setScope("current");route(resume.address);}
        }catch{setSelected([]);}
      }
      if(force)setWorkEpoch(e=>e+1);
      setLoaded(previous=>data.sources?data.coverage.map(c=>c.scope):force?previous.filter(s=>data.coverage.some(c=>c.scope===s)):restoreSelection(data));
    } catch(e){setFailure(errorText(e));}
    finally{setBusy(false);}
  };
  useEffect(()=>{void refresh();},[]);
  const contexts=useMemo(()=>library?.nodes??[],[library]);
  function choose(ids:string[]){
    setSelected(ids);
    const keys=contexts.filter(n=>ids.includes(n.address)).map(personalKey);
    try{localStorage.setItem("selection:"+library?.registry_key,JSON.stringify(keys));}catch{setFailure("Cannot save selection in this browser.");}
    setOffset(0);
  }
  useEffect(()=>{
    const last=contexts.find(n=>n.address===current);
    if(library?.sources&&last){
      try{localStorage.setItem("position:"+library.registry_key,personalKey(last));}catch{setFailure("Cannot save position in this browser.");}
    }
  },[library,current,contexts]);
  const routeDetail=useQuery(address&&library?{observation:library.observation,loaded:loaded.slice().sort(),operation:"detail",address}:null);
  const routeNode=routeDetail.data?.node;
  const routeOwner=routeNode?.role==="current"?routeNode.address:routeNode?.owner_occurrence;
  const selectedContext=contexts.find(n=>n.address===(routeOwner??current));
  const currentAllowed=scope==="current"&&!!selectedContext&&loaded.includes(selectedContext.scope);
  // A stale selection must not silently broaden the current scope.
  const blocked=scope==="current"&&!currentAllowed;
  const common=library&&!blocked?{observation:library.observation,loaded:loaded.slice().sort(),
    ...(scope==="selected"?{selected}:{}),
    ...(currentAllowed?{current:selectedContext!.address}:{} )}:null;
  const [origin,setOrigin]=useState("");
  const grouped=!!library?.sources&&view==="knowledge"&&!term&&scope!=="current";
  const roots=contexts.filter(n=>scope==="all"||selected.includes(n.address));
  const browse=useQuery(address&&common&&!grouped?{...common,operation:term?"search":view==="edges"?"edges":"nodes",
    ...(term?{text:term}:view==="knowledge"?{tree:true,effective_tree:true,...(origin?{roles:[origin]}:{})}:{}),...(kinds.length?{kinds}:{}),...(view==="edges"&&!term?{incident:true}:{}),offset,limit:pageSize}:null);
  const detail=useQuery(address&&common&&(scope!=="current"||routeDetail.data||routeDetail.error)?{...common,operation:"detail",address}:null);
  const [usageId,setUsageId]=useState("");
  const usages=useQuery(usageId&&library?{observation:library.observation,loaded,operation:"usages",address:usageId,limit:250}:null);
  const foundNodes=browse.data?.nodes??[];
  const tree=useMemo(()=>treeData(foundNodes,contexts,library?.tree_metadata),[foundNodes,contexts,library]);
  const [reading,setReading]=useState<{name:string;rows:Node[]}>();
  async function entryAction(key:string,n:Node){
    if(!common||!library)return;
    const owner=contexts.find(c=>c.address===n.owner_occurrence);
    const info=library.tree_metadata?.[n.address];
    try{
      if(key==="usage"){setUsageId(n.object);return;}
      if(key==="copy"){await navigator.clipboard.writeText(info?.label??n.object);return;}
      if(key==="origin"&&info?.original){setScope("all");route(info.original);return;}
      if(key==="open"||!owner){open(n);return;}
      if(!library.editable_scopes?.includes(owner.scope)){
        if(!library.sources||library.sources[owner.scope]?.revision||library.sources[owner.scope]?.mode!=="YAML"){
          setRevealError("This source is read only. Open its project in Library to review the available options.");return;
        }
        if(!window.confirm("Enable local editing for every Node in "+owner.scope.split(" · ")[0]+" for this session? Automatic generation also writes the official files unless paused."))return;
        replaceLibrary(await request("project",{scope:owner.scope,action:"edit"}));
      }
      const spec={...common,operation:"detail" as const,address:key==="add"?owner.address:n.address};
      if(key==="add")setDraft({node:owner,spec,create:true,original:{title:"",statement:"",why:"",group:info?.group??""}});
      else if(n.kind==="topic")setTopicDraft({node:n,spec,create:false});
      else{
        const d=(await query(spec)).detail!;
        setDraft({node:n,spec,original:{title:text(d.title),statement:text(d.statement),why:text(d.why),group:text(d.group)}});
      }
    }catch(e){setRevealError(errorText(e));}
  }
  async function reveal(){
    if(!common||!address)return;
    setRevealBusy(true);setRevealError("");
    try{
      const result=await query({...common,operation:"nodes",tree:true,effective_tree:true,address,limit:pageSize});
      if(result.page?.reveal!=="found"){setRevealError("Exact object is outside this scope or observation.");return;}
      setOrigin("");setTerm("");setSearch("");setKinds([]);setView("knowledge");setOffset(result.page.offset);setRevealEpoch(e=>e+1);
    }catch(e){setRevealError(errorText(e));}
    finally{setRevealBusy(false);}
  }
  const open=(n:Node)=>{
    if(n.role==="current")setCurrent(n.address);
    else if(n.owner_occurrence)setCurrent(n.owner_occurrence);
    route(n.address);
  };
  function workspace(){
    const root=contexts.find(n=>selected.includes(n.address));
    if(!root){route(null);return;}
    openLibrary(root);
    setScope("selected");
  }
  const openLibrary=(n:Node)=>{setCurrent(n.address);setScope("current");setView("knowledge");setTerm("");setSearch("");setKinds([]);setOffset(0);route(n.address);};
  // Browser history may bring back an exact Context address; resolve only
  // against the current library, never substitute a newer revision.
  useEffect(()=>{
    if(routeOwner&&contexts.some(n=>n.address===routeOwner))setCurrent(routeOwner);
  },[routeOwner,contexts]);
  function replaceLibrary(data:Response){
    if(data.sources){
      const keys=new Set(contexts.filter(n=>selected.includes(n.address)).map(n=>
        personalKey(data.replacement&&!data.sources![n.scope]?{...n,scope:data.replacement}:n)));
      const next=(data.nodes??[]).filter(n=>keys.has(personalKey(n)));
      setSelected(next.map(n=>n.address));
      if(data.replacement){
        try{localStorage.setItem("selection:"+data.registry_key,JSON.stringify(next.map(personalKey)));}catch{setFailure("Cannot save selection.");}
        setSaveNotice({message:"Project ready in Library. The original files are unchanged.",warning:false});
      }
      setLoaded(data.coverage.map(c=>c.scope));
    }
    setLibrary(data);
  }
  const drag=useRef<Node|undefined>(undefined);
  async function moveRule(direction:"up"|"down"|Position,node=routeNode,anchor?:Node){
    const context=contexts.find(c=>c.address===node?.owner_occurrence);
    if(!library||!node||!context||moving)return;
    setMoving(true);setRevealError("");
    try{
      const next=await request("move-rule",{observation:library.observation,loaded,address:node.address,direction,anchor:anchor?.address});
      replaceLibrary(next);
      const owner=next.nodes?.find(n=>n.scope===context.scope&&n.object===context.object);
      if(owner){
        setCurrent(owner.address);
        const lookup=await query({observation:next.observation,loaded,current:owner.address,operation:"lookup",address:node.object});
        const moved=lookup.nodes?.find(n=>n.role==="local");
        route(moved?.address??owner.address);
        setRevealEpoch(e=>e+1);
      }
    }catch(e){setRevealError(errorText(e));}
    finally{setMoving(false);}
  }
  function resetPage(){setOffset(0);}
  function saved(result:RuleEditResult,kind="Rule"){
    setDraft(undefined);setTopicDraft(undefined);setExplanationDraft(undefined);
    const number=result.saved_node?.kind===kind.toLowerCase()&&result.saved_node.aliases.find(alias=>/^#[1-9][0-9]*$/.test(alias));
    setSaveNotice({message:result.warning??[kind,number,"saved. Accepted packages are unchanged."].filter(Boolean).join(" "),warning:!!result.warning});
    if(result.library)replaceLibrary(result.library);
    else setFailure(kind+" saved, but observation needs explicit refresh.");
    if(result.saved_node){setOrigin("");setTerm("");setSearch("");setKinds([]);setView("knowledge");setOffset(0);setRevealEpoch(e=>e+1);open(result.saved_node);}
  }
  return <div className="app">
    {address&&<a className="skip-link" href="#object-document" onClick={e=>{e.preventDefault();document.getElementById("object-document")?.focus();}}>Skip to document</a>}
    <header className="toolbar">
      <button className="brand" onClick={()=>route(null)}>Context<span>Canon</span></button>
      <Button type={address||showChanges||showWork||showKnowledge?"text":"primary"} onClick={()=>route(null)}>Library</Button>
      {library?.sources&&<Button type={address?"primary":"text"} disabled={!selected.length} onClick={workspace}>Workspace</Button>}
      <Button type={showChanges?"primary":"text"} onClick={()=>{location.hash="/changes";}}>Changes</Button>
      <Button type={showWork?"primary":"text"} onClick={()=>{location.hash="/work";}}>Issues &amp; Work</Button>
      <Button type={showKnowledge?"primary":"text"} onClick={()=>{location.hash="/knowledge";}}>Learning</Button>
      <div className="toolbar-space"/>
      <Tooltip title="Reobserve only the authorized workspaces; accepted packages do not change"><Button loading={busy} onClick={()=>void refresh(true)}>Refresh</Button></Tooltip>
      <span className="local-indicator">Local</span>
    </header>
    {reading&&<Modal open title={reading.name} footer={null} onCancel={()=>setReading(undefined)}>
      {library&&reading.rows.map(n=><ReadingEntry key={n.address} node={n} observation={library.observation} open={()=>{setReading(undefined);open(n);}}/>)}
    </Modal>}
    {draft&&<RuleEditor draft={draft} close={()=>setDraft(undefined)} saved={saved}/>}
    {topicDraft&&<TopicEditor personal={!!library?.sources} copy={copyReferences} copied={copiedReferences} draft={topicDraft} close={()=>setTopicDraft(undefined)} saved={result=>saved(result,"Topic")}/>}
    {explanationDraft&&<ExplanationEditor draft={explanationDraft} close={()=>setExplanationDraft(undefined)} saved={result=>saved(result,"Explanation")}/>}
    {saveNotice&&<Alert className="top-alert" showIcon type={saveNotice.warning?"warning":"success"} message={saveNotice.message} closable onClose={()=>setSaveNotice(undefined)}/>}
    {failure&&<Alert className="top-alert" type="error" showIcon message="Observation unavailable" description={failure}/>}
    {busy&&!library&&<div className="initial"><Spin size="large"/><h2>Loading authorized Contexts</h2><p>Reading exact authority and accepted packages…</p></div>}
    {library&&<>
      {!library.sources&&<div className="coverage-strip"><CoverageLine coverage={library.coverage.filter(c=>loaded.includes(c.scope))}/>
        <span className="muted">Observation {short(library.observation)}</span></div>}
      {showKnowledge?<Knowledge loaded={loaded} contexts={contexts} epoch={library.observation+":"+workEpoch} refreshContext={()=>void refresh(true)}/>:showWork?<Work loaded={loaded} contexts={contexts} epoch={library.observation+":"+workEpoch} initialContext={undefined}/>:showChanges?<Changes scopes={library.processing_scopes??[]} writable={library.work_edit_scopes??[]} nodes={library.processing_nodes??{}} epoch={library.observation+":"+workEpoch}/>:!address&&library.sources?<Sources workspace={workspace} data={library} selected={selected} choose={choose} open={openLibrary} update={replaceLibrary}/>:!address?<Library data={library} loaded={loaded} setLoaded={values=>{setLoaded(values);rememberSelection(library,values);resetPage();}} open={openLibrary}/>:<>
        <div className="controls">
          {library.sources&&<strong>Show</strong>}
          <Segmented aria-label="View scope" options={[{label:library.sources?"Entire Library":"All loaded Contexts",value:"all"},...(library.sources?[{label:"Workspace ("+selected.length+")",value:"selected"}]:[]),{label:library.sources?"This Node only":"Current Context",value:"current"}]}
            value={scope} onChange={v=>{if(v==="selected"&&(!selectedContext||!selected.includes(selectedContext.address))){
              if(!selected.length){route(null);return;}
              setCurrent(selected[0]);route(selected[0]);
            }
            setScope(v as "all"|"current"|"selected");resetPage();}}/>
          {library.sources&&selectedContext&&!selected.includes(selectedContext.address)&&<Button onClick={()=>choose([...selected,selectedContext.address])}>Add to selection</Button>}
          {scope==="current"&&<Select aria-label="Current Context" value={selectedContext?.address}
            placeholder="Select Context" options={contexts.filter(n=>loaded.includes(n.scope)).map(n=>({value:n.address,label:n.label+" · "+n.scope}))}
            onChange={v=>{setCurrent(v);route(v);resetPage();}}/>}
          <Select className="view-mode" aria-label="View" value={view} options={[{label:"Context view",value:"knowledge"},{label:"Raw Nodes",value:"nodes"},{label:"Raw Edges",value:"edges"}]}
            onChange={v=>{setView(v);setKinds([]);resetPage();}}/>
          <Input.Search aria-label="Search observed objects" placeholder="Search text or ID" value={search} allowClear
            onChange={e=>{setSearch(e.target.value);if(!e.target.value){setTerm("");resetPage();}}}
            onSearch={v=>{setTerm(v.trim());resetPage();}}/>
        </div>
        {blocked?<div className="initial"><Alert type="warning" message="Current Context is not in this observation" description="Select an exact observed Context or explicitly switch to all loaded Contexts."/>
          <Button className="spaced" onClick={()=>setScope("all")}>All loaded Contexts</Button></div>:<div className="work-area" style={{"--tree-width":treeWidth?treeWidth+"px":"36%"} as React.CSSProperties}>
          <aside className="sidebar" aria-label="Knowledge navigation">
            {library.sources&&selectedContext&&<div className="view-note">
              {scope==="selected"?selected.length+" Nodes checked in Library":scope==="current"?"Only "+selectedContext.label+" and its accepted entries":"Every available Node in Library"}
              <Access key={selectedContext.scope} scope={selectedContext.scope} data={library} update={replaceLibrary}/>
            </div>}
            <Button size="small" disabled={!address||!common} loading={revealBusy} onClick={()=>void reveal()}>Reveal selected object</Button>
            {routeNode&&<Button size="small" onClick={()=>setUsageId(routeNode.object)}>Find Usages</Button>}
            {usageId&&<Modal open title="Usages in loaded projects" footer={null} onCancel={()=>setUsageId("")}>
              {usages.error?<Alert type="error" message={usages.error}/>:!usages.data?<Spin/>:<>
                <p>Matching occurrences and direct references. {usages.data.page?.has_more?"Showing the first 250.":""}</p>
                <NodeRows nodes={usages.data.nodes??[]} open={n=>{setUsageId("");setScope("all");open(n);}}/>
              </>}
            </Modal>}
            {routeNode?.role==="local"&&routeNode.kind==="rule"&&library.editable_scopes?.includes(routeNode.scope)&&
              <div className="rule-order"><span>Rule order</span>
                <Button size="small" disabled={moving} onClick={()=>void moveRule("up")}>↑ Move up</Button>
                <Button size="small" disabled={moving} onClick={()=>void moveRule("down")}>↓ Move down</Button>
              </div>}
            <RuleClipboard key={library.observation} data={library} loaded={loaded} node={routeNode} saved={data=>{
              replaceLibrary(data);
              const owner=data.nodes?.find(n=>n.scope===selectedContext?.scope&&n.object===selectedContext?.object);
              if(owner)openLibrary(owner);else route(null);
            }}/>
            {revealError&&<Alert type="warning" message={revealError} closable onClose={()=>setRevealError("")}/>}
            <div className="side-heading"><h2>{term?"Search results":view==="knowledge"?"Context":view==="nodes"?"Raw Nodes":"Raw Edges"}</h2>
              <Select mode="multiple" aria-label="Filter types" placeholder="All types" value={kinds.length?kinds:["all"]} onChange={v=>{
                  setKinds(v[v.length-1]==="all"?[]:v.filter(k=>k!=="all"));resetPage();}}
                options={[{value:"all",label:"All types"},...(view==="edges"&&!term?["parent","reference","contains","effective","requires","optional","override","remove","removed","explains"]:["context","rule","topic","resource","resource-path","package-file","exception","explanation"]).map(v=>({value:v,label:v}))]}/></div>
            {view==="knowledge"&&!term&&<Select aria-label="Filter by origin" value={origin} style={{width:"100%"}}
              options={[{value:"",label:"All origins"},{value:"local",label:"Local entries"},{value:"inherited",label:"Inherited entries"}]}
              onChange={v=>{setOrigin(v);resetPage();}}/>}
            <TreeActions.Provider value={{library,drag,busy:moving,move:moveRule,action:entryAction,read:(name,rows)=>setReading({name,rows})}}>
            {grouped?roots.map(root=><WorkspaceBranch origin={origin} key={root.address+origin+JSON.stringify(kinds)}
              root={root} observation={library.observation} active={root.address===selectedContext?.address}
              address={address} kinds={kinds} open={open} reveal={revealEpoch}/>):browse.error?<Alert type="warning" message={browse.error}/>:!browse.data?<div className="initial"><Spin/><p>Loading observed objects…</p></div>:
              term||view==="nodes"?<NodeRows nodes={foundNodes} open={open}/>:view==="edges"?<EdgeRows edges={browse.data.edges??[]} open={route}/>:
              tree.length?<Tree aria-label="Observed knowledge tree" key={library.observation+scope+selectedContext?.address+offset+revealEpoch} treeData={tree} defaultExpandAll
                selectedKeys={[address]} onSelect={keys=>{const n=foundNodes.find(x=>x.address===keys[0]);if(n)open(n);else if(typeof keys[0]==="string"&&keys[0].startsWith("occ:"))route(keys[0]);}}/>:<Empty description="No observed objects"/>}
            </TreeActions.Provider>
            {browse.data?.page&&<div className="pagination"><Button size="small" disabled={!offset} onClick={()=>setOffset(Math.max(0,offset-pageSize))}>Previous</Button>
              <span role="status">{(browse.data.nodes??browse.data.edges??[]).length?offset+1:0}–{offset+(browse.data.nodes??browse.data.edges??[]).length} / {browse.data.page.observed_count} observed</span>
              <Button size="small" disabled={!browse.data.page.has_more} onClick={()=>setOffset(offset+pageSize)}>Next</Button></div>}
            {browse.data?.page?.search_bound_reached&&<p className="muted">Search bound reached. Refine your search.</p>}
          </aside>
          <div className="tree-divider" role="separator" aria-label="Tree width" aria-orientation="vertical"
            tabIndex={0} title="Drag or use arrow keys to resize the tree"
            onPointerDown={e=>{if(e.button===0)e.currentTarget.setPointerCapture(e.pointerId);}}
            onPointerMove={e=>{
              if(!e.currentTarget.hasPointerCapture(e.pointerId))return;
              const area=e.currentTarget.parentElement!;
              resizeTree(area,e.clientX-area.getBoundingClientRect().left);
            }}
            onKeyDown={e=>{
              if(e.key!=="ArrowLeft"&&e.key!=="ArrowRight")return;
              e.preventDefault();
              resizeTree(e.currentTarget.parentElement!,e.currentTarget.previousElementSibling!.clientWidth+(e.key==="ArrowRight"?24:-24));
            }}/>
          <div className="reader-pane">
          {routeNode&&library.tree_metadata?.[routeNode.address]?.original&&<Button onClick={()=>void entryAction("origin",routeNode)}>Open current source</Button>}
          <Document owner={selectedContext} result={detail.data} error={detail.error} pending={!detail.data&&!detail.error} all={()=>setScope("all")} open={route} spec={address&&common?{...common,operation:"detail",address}:null} navigate={open} editable={!!detail.data?.node&&!!library.editable_scopes?.includes(detail.data.node.scope)} edit={setDraft} editTopic={setTopicDraft} editExplanationDraft={setExplanationDraft}/></div>
        </div>}
      </>}
    </>}
  </div>;
}

createRoot(document.getElementById("root")!).render(
  <ConfigProvider theme={{token:{colorPrimary:"#235d70",colorText:"#26343c",borderRadius:6,fontFamily:"Inter, system-ui, -apple-system, sans-serif",colorBgContainer:"#ffffff"}}}><App/></ConfigProvider>
);
