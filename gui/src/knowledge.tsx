import React,{useEffect,useRef,useState} from "react";
import {Alert,Button,Checkbox,Input,Modal,Select,Segmented,Spin,Tag} from "antd";
import {request} from "./api";
import type {Node} from "./api";
import {ProcessHelp} from "./process-help";

type Ref={sha256:string;size:number};
type SourceRev={id:string;owner:string;title:string;path:string;revision:string;original:Ref;representation:Ref};
type InterpretationRev={id:string;owner:string;title:string;text:string;excerpts:string[];revision:string};
type Versions<T>={id:string;current:T;revisions:T[]};
type Excerpt={id:string;owner:string;source:string;source_revision:string;start:number;end:number;quote:Ref;text:string};
type Basis={kind:string;id:string;revision:string};
type Proposal={title:string;statement:string;why:string;group:string};
type Lesson={id:string;owner:string;title:string;lesson:string;basis:Basis[];proposed_rule:Proposal|null;promotion:{state:string;rule_id:string;before:Ref;after:Ref}|null};
type Payload={knowledge:{ledger_revision:Ref|null;revision:string;sources:Versions<SourceRev>[];excerpts:Excerpt[];interpretations:Versions<InterpretationRev>[];lessons:Lesson[]};editable:boolean;authoring:boolean;nodes:string[];tasks:{tasks:{id:string;record:{reviews:{id:string;disposition:string}[]}}[]};markdown:string};
type SourcePreview={text:string;revision:Ref;source?:string;source_revision?:string;path?:string};
type Draft={op:string;id:string;owner:string;title:string;path:string;text:string;excerpts:string[];basis:string[];proposal:boolean;ruleTitle:string;statement:string;why:string;group:string;ruleId:string;actor:string;rationale:string;preview?:SourcePreview;excerpt?:Excerpt;authority?:Ref};
const errorText=(e:unknown)=>e instanceof Error?e.message:String(e);
const short=(s:string)=>s.slice(0,12);
// DOM textarea normalizes CRLF and lone CR to LF. Map its UTF-16 offset
// back to the original UTF-8 representation instead of hashing normalized text.
function originalOffset(original:string,offset:number){
  let i=0,j=0;
  while(i<original.length&&j<offset){
    if(original[i]==="\r"&&original[i+1]==="\n")i+=2;
    else i++;
    j++;
  }
  return new TextEncoder().encode(original.slice(0,i)).length;
}
const fresh=(op:string,owner:string,id=""):Draft=>({op,id:id||"K-"+crypto.randomUUID(),owner,title:"",path:"",text:"",excerpts:[],basis:[],proposal:false,ruleTitle:"",statement:"",why:"",group:"Learning",ruleId:"RULE-"+crypto.randomUUID(),actor:"",rationale:""});
function download(content:string){const a=document.createElement("a"),url=URL.createObjectURL(new Blob([content],{type:"text/markdown;charset=utf-8"}));a.href=url;a.download="knowledge-learning.md";document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);}

export function Knowledge({loaded,contexts,epoch,refreshContext}:{loaded:string[];contexts:Node[];epoch:string;refreshContext:()=>void}){
  const scopes=[...new Set(contexts.filter(n=>loaded.includes(n.scope)).map(n=>n.scope))].sort();
  const [scope,setScope]=useState("");
  const [node,setNode]=useState("");
  const [data,setData]=useState<Payload>();
  const [filter,setFilter]=useState("all");
  const [term,setTerm]=useState("");
  const [reader,setReader]=useState<SourcePreview>();
  const [readerOwner,setReaderOwner]=useState("");
  const [selection,setSelection]=useState<{start:number;end:number}>();
  const readerElement=useRef<HTMLTextAreaElement>(null);
  const [d,setD]=useState<Draft>();
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  const [refresh,setRefresh]=useState(0);
  const key=JSON.stringify(loaded.slice().sort());
  const base={scope,loaded:JSON.parse(key)};
  useEffect(()=>{
    setData(undefined);setError("");setReader(undefined);setSelection(undefined);setD(undefined);setNode("");
    if(!scope||!loaded.includes(scope))return;
    const ctl=new AbortController();
    request("knowledge-records",{scope,loaded:JSON.parse(key)},ctl.signal).then(r=>{if(!ctl.signal.aborted)setData(r as unknown as Payload);})
      .catch(e=>{if(!ctl.signal.aborted)setError(errorText(e));});
    return()=>ctl.abort();
  },[scope,key,epoch,refresh]);
  function start(op:string,owner=node||data?.nodes[0]||"."){setError("");setD(fresh(op,owner));}
  function change<K extends keyof Draft>(k:K,v:Draft[K]){setD(old=>old?{...old,[k]:v,...(k==="path"?{preview:undefined}:{})}:old);}
  function match(owner:string,...text:string[]){return (!node||owner===node)&&text.join(" ").toLowerCase().includes(term.toLowerCase());}
  async function previewFile(){
    if(!d)return;setBusy(true);setError("");
    const path=d.path;
    try{
      const preview=await request("knowledge-preview",{...base,command:{op:"file",path}}) as unknown as SourcePreview;
      setD(current=>current?.path===path?{...current,preview}:current);
    }
    catch(e){setError(errorText(e));}finally{setBusy(false);}
  }
  async function openSource(id:string,r:SourceRev){
    setBusy(true);setError("");setReader(undefined);setSelection(undefined);
    try{setReader(await request("knowledge-preview",{...base,command:{op:"source",id,revision:r.revision}}) as unknown as SourcePreview);setReaderOwner(r.owner);}
    catch(e){setError(errorText(e));}finally{setBusy(false);}
  }
  function readSelection(){
    const t=readerElement.current;
    if(!reader||!t||t.selectionEnd<=t.selectionStart)return undefined;
    const start=originalOffset(reader.text,t.selectionStart),end=originalOffset(reader.text,t.selectionEnd);
    return end>start?{start,end}:undefined;
  }
  function updateSelection(){setSelection(readSelection());}
  async function makeExcerpt(){
    if(!reader?.source)return;
    // Read the current DOM range directly on the explicit action. React's
    // selection event may not fire for every keyboard/read-only selection.
    const selected=readSelection();
    if(!selected){setError("Select a nonempty passage in the exact source reader first.");return;}
    setBusy(true);setError("");
    try{const r=await request("knowledge-preview",{...base,command:{op:"excerpt",source:reader.source,revision:reader.source_revision,start:selected.start,end:selected.end}}) as unknown as Excerpt;
      setD({...fresh("excerpt-create",readerOwner),excerpt:r});}
    catch(e){setError(errorText(e));}finally{setBusy(false);}
  }
  async function preparePromotion(l:Lesson){
    setBusy(true);setError("");
    try{const r=await request("knowledge-preview",{...base,command:{op:"authority",id:l.id}}) as unknown as {authority:Ref};
      setD({...fresh("prepare-promotion",l.owner,l.id),authority:r.authority});}
    catch(e){setError(errorText(e));}finally{setBusy(false);}
  }
  async function save(){
    if(!d||!data?.editable)return;
    setBusy(true);setError("");
    try{
      let command:Record<string,unknown>;
      if(d.op==="source-create"||d.op==="source-revise"){
        if(!d.preview)throw new Error("Observe exact source first");
        command={op:d.op,id:d.id,owner:d.owner,title:d.title,path:d.path,original:d.preview.revision,representation:d.preview.revision};
      }else if(d.op==="excerpt-create"){
        const e=d.excerpt!;command={op:d.op,id:d.id,owner:d.owner,source:e.source,source_revision:e.source_revision,start:e.start,end:e.end,quote:e.quote};
      }else if(d.op==="interpretation-create"||d.op==="interpretation-revise"){
        command={op:d.op,id:d.id,owner:d.owner,title:d.title,text:d.text,excerpts:d.excerpts};
      }else if(d.op==="lesson-create"){
        command={op:d.op,id:d.id,owner:d.owner,title:d.title,lesson:d.text,basis:d.basis.map(s=>JSON.parse(s)),proposed_rule:d.proposal?{title:d.ruleTitle,statement:d.statement,why:d.why,group:d.group}:null};
      }else if(d.op==="prepare-promotion"){
        command={op:d.op,id:d.id,rule_id:d.ruleId,authority:d.authority};
      }else{command={op:"apply-promotion",id:d.id};}
      const response=await request("knowledge-apply",{...base,command,expected:data.knowledge.ledger_revision,actor:d.actor,rationale:d.rationale});
      setData(response as unknown as Payload);setD(undefined);
      if(d.op==="apply-promotion")refreshContext();
    }catch(e){setError(errorText(e));}finally{setBusy(false);}
  }
  const k=data?.knowledge;
  const sourceMode=d&&["source-create","source-revise"].includes(d.op);
  const interpMode=d&&["interpretation-create","interpretation-revise"].includes(d.op);
  const lessonMode=d?.op==="lesson-create";
  const basisOptions=[...(k?.interpretations??[]).flatMap(i=>i.revisions.map(r=>({value:JSON.stringify({kind:"interpretation",id:i.id,revision:r.revision}),label:i.id+" · "+r.title+" · "+short(r.revision)}))),
    ...(data?.tasks.tasks??[]).flatMap(t=>t.record.reviews.filter(r=>r.disposition==="accepted").map(r=>({value:JSON.stringify({kind:"task-review",id:t.id,revision:r.id}),label:"Accepted task "+t.id+" · "+short(r.id)})))];
  const allowed=!!d&&!!d.actor.trim()&&!!d.rationale.trim()&&!!d.id.trim()&&
    (!sourceMode||!!d.title.trim()&&!!d.preview)&&(!interpMode||!!d.title.trim()&&!!d.text.trim()&&d.excerpts.length>0)&&
    (!lessonMode||!!d.title.trim()&&!!d.text.trim()&&d.basis.length>0&&(!d.proposal||!!d.ruleTitle.trim()&&!!d.statement.trim()&&!!d.why.trim()&&!!d.group.trim()))&&
    (d.op!=="prepare-promotion"||!!d.ruleId.trim()&&!!d.authority);
  return <main className="library changes knowledge-panel">
    <div className="eyebrow">Knowledge evolution · original ≠ interpretation ≠ rule</div><h1>Sources &amp; Learning</h1>
    <p className="muted">Explicit project-owned text capture. Historical sources remain immutable; interpretations and lessons are non-normative until explicit promotion.</p>
    <div className="change-controls">
      <Select aria-label="Knowledge workspace" placeholder="Select loaded workspace" value={scope||undefined} options={scopes.map(s=>({label:s,value:s}))} disabled={busy} onChange={setScope}/>
      {data&&<Select aria-label="Knowledge Context" value={node} options={[{label:"All Contexts in workspace",value:""},...data.nodes.map(s=>({label:s,value:s}))]} onChange={setNode}/>}
      <Segmented value={filter} options={[{label:"All",value:"all"},{label:"Sources",value:"source"},{label:"Interpretations",value:"interpretation"},{label:"Lessons",value:"lesson"}]} onChange={setFilter}/>
      <Input.Search placeholder="Find source, excerpt or lesson" allowClear onSearch={setTerm}/>
      <Button onClick={()=>setRefresh(n=>n+1)} disabled={!scope||busy}>Observe records</Button>
    </div>
    {busy&&<p role="status"><Spin size="small"/> Observing exact knowledge revisions…</p>}
    {error&&<Alert type="error" message={error} description="Reobserve current records before retrying."/>}
    {scope&&!data&&!error&&<p role="status">Loading authorized records…</p>}
    {k&&data&&<>
      <p className="muted">Observation {short(k.revision)} · {data.editable?"Project-owned record writes enabled":"Read-only"} · {data.authoring?"Context authoring enabled":"Promotion not authorized"}</p>
      <div className="change-controls">
        <Button disabled={!data.editable||busy} onClick={()=>start("source-create")}>Capture source</Button>
        <Button disabled={!data.editable||busy||!k.excerpts.length} onClick={()=>start("interpretation-create")}>New interpretation</Button>
        <Button disabled={!data.editable||busy||!basisOptions.length} onClick={()=>start("lesson-create")}>Record lesson</Button>
        <Button onClick={()=>download(data.markdown)}>Download knowledge view</Button>
      </div>
      {(filter==="all"||filter==="source")&&<>
        <h2>Sources and excerpts</h2>
        {k.sources.filter(s=>match(s.current.owner,s.id,s.current.title,s.current.path)).map(s=><section key={s.id} className="change-card">
          <strong>{s.current.title}</strong><p className="muted">{s.id} · {s.current.owner} · {s.current.path}</p>
          {s.revisions.map((r,i)=><div key={r.revision} className="change-compact"><span>Revision {i+1} · {short(r.revision)} {r.revision===s.current.revision?"":"(retained)"}</span><Button size="small" onClick={()=>void openSource(s.id,r)}>Read exact source</Button></div>)}
          <Button disabled={!data.editable||busy} size="small" onClick={()=>setD({...fresh("source-revise",s.current.owner,s.id),title:s.current.title,path:s.current.path})}>Capture new revision</Button>
        </section>)}
        {reader&&<section className="change-card"><h3>Exact source reader</h3><p className="muted">{reader.source} · {reader.source_revision} · Select text to create a byte-anchored excerpt.</p>
          <textarea ref={readerElement} aria-label="Exact retained source" className="source-reader" readOnly value={reader.text} onSelect={updateSelection} onKeyUp={updateSelection} onMouseUp={updateSelection}/>
          <p className="muted">{selection?"Selected original bytes "+selection.start+"–"+selection.end:"Select a passage using the mouse or keyboard."}</p>
          <Button disabled={!data.editable||busy} onMouseDown={e=>e.preventDefault()} onClick={()=>void makeExcerpt()}>Create excerpt from selection</Button>
          <Button type="text" onClick={()=>{setReader(undefined);setSelection(undefined);}}>Close reader</Button>
        </section>}
        {k.excerpts.filter(e=>match(e.owner,e.id,e.source,e.text)).map(e=><section className="change-card" key={e.id}><strong>Excerpt {e.id}</strong><p className="muted">{e.source} · {short(e.source_revision)} · bytes {e.start}–{e.end}</p><blockquote>{e.text}</blockquote></section>)}
      </>}
      {(filter==="all"||filter==="interpretation")&&<><h2>Interpretations</h2>
        {k.interpretations.filter(i=>match(i.current.owner,i.id,i.current.title,i.current.text)).map(i=><section key={i.id} className="change-card"><strong>{i.current.title}</strong><p className="muted">{i.id} · {i.current.owner} · {i.revisions.length} revision(s)</p>
          <p className="preserve-text">{i.current.text}</p><p>Excerpts: {i.current.excerpts.join(", ")}</p>
          <details><summary>Exact revision history</summary>{i.revisions.map(r=><div key={r.revision}><p>{r.revision}</p><p className="preserve-text">{r.text}</p></div>)}</details>
          <Button size="small" disabled={!data.editable||busy} onClick={()=>setD({...fresh("interpretation-revise",i.current.owner,i.id),title:i.current.title,text:i.current.text,excerpts:i.current.excerpts})}>Revise interpretation</Button></section>)}</>}
      {(filter==="all"||filter==="lesson")&&<><h2>Lessons</h2>
        {k.lessons.filter(l=>match(l.owner,l.id,l.title,l.lesson)).map(l=><section className="change-card" key={l.id}>
          <div className="change-heading"><strong>{l.title}</strong><span><Tag>{l.promotion?.state??"not promoted"}</Tag><ProcessHelp process="lesson" state={l.promotion?.state??"not-promoted"}/></span></div>
          <p className="muted">{l.id} · {l.owner}</p><p className="preserve-text">{l.lesson}</p>
          <p>Evidence: {l.basis.map(b=>b.kind+" "+b.id+" · "+short(b.revision)).join("; ")}</p>
          {l.proposed_rule&&<details><summary>Non-normative Rule proposal</summary><h4>{l.proposed_rule.title}</h4><p>{l.proposed_rule.statement}</p><p>Why: {l.proposed_rule.why}</p></details>}
          {l.proposed_rule&&!l.promotion&&<Button disabled={!data.authoring||busy} onClick={()=>void preparePromotion(l)}>Prepare promotion</Button>}
          {l.promotion?.state==="prepared"&&<><p className="muted">Prepared {l.promotion.rule_id} · exact pre/postimage {short(l.promotion.before.sha256)} / {short(l.promotion.after.sha256)}</p><Button disabled={!data.authoring||busy} onClick={()=>setD(fresh("apply-promotion",l.owner,l.id))}>Apply promotion</Button></>}
        </section>)}</>}
    </>}
    {d&&data&&<Modal open maskClosable={false} title={d.op.replaceAll("-"," ")} onCancel={()=>{if(!busy)setD(undefined);}} footer={null}>
      {error&&<Alert type="error" message={error}/>}
      <div className="rule-editor">
        {!d.op.includes("promotion")&&<>
          <label htmlFor="knowledge-id">Stable ID</label><Input id="knowledge-id" value={d.id} disabled={d.op.endsWith("revise")} onChange={e=>change("id",e.target.value)}/>
          <label>Owning Context</label><Select aria-label="Knowledge owner" value={d.owner} disabled={d.op.endsWith("revise")} options={data.nodes.map(s=>({label:s,value:s}))} onChange={v=>change("owner",v)}/>
        </>}
        {(sourceMode||interpMode||lessonMode)&&<><label htmlFor="knowledge-title">Title</label><Input id="knowledge-title" value={d.title} onChange={e=>change("title",e.target.value)}/></>}
        {sourceMode&&<><p>Capture explicitly authorized, project-owned UTF-8 bytes. Do not capture private material into a project checkpoint.</p>
          <label htmlFor="knowledge-path">Source path (repo-relative)</label><Input id="knowledge-path" value={d.path} onChange={e=>change("path",e.target.value)}/>
          <Button loading={busy} disabled={!d.path.trim()} onClick={()=>void previewFile()}>Observe exact source</Button>
          {d.preview&&<><p className="muted">{d.preview.revision.sha256}</p><pre className="source-view">{d.preview.text}</pre></>}
        </>}
        {d.excerpt&&<><p>Exact byte selector {d.excerpt.start}–{d.excerpt.end} · {d.excerpt.source_revision}</p><blockquote>{d.excerpt.text}</blockquote></>}
        {(interpMode||lessonMode)&&<><label htmlFor="knowledge-text">{lessonMode?"Lesson":"Interpretation"}</label><Input.TextArea id="knowledge-text" value={d.text} onChange={e=>change("text",e.target.value)}/></>}
        {interpMode&&<><label>Exact excerpts</label><Select mode="multiple" aria-label="Exact excerpts" value={d.excerpts} options={(k?.excerpts??[]).map(e=>({label:e.id+" · "+e.text.slice(0,70),value:e.id}))} onChange={v=>change("excerpts",v)}/></>}
        {lessonMode&&<><label>Evidence basis</label><Select mode="multiple" aria-label="Lesson evidence basis" value={d.basis} options={basisOptions} onChange={v=>change("basis",v)}/>
          <Checkbox checked={d.proposal} onChange={e=>change("proposal",e.target.checked)}>Propose a local Rule</Checkbox>
          {d.proposal&&<><label htmlFor="proposed-title">Rule title</label><Input id="proposed-title" value={d.ruleTitle} onChange={e=>change("ruleTitle",e.target.value)}/>
            <label htmlFor="proposed-statement">Rule statement</label><Input.TextArea id="proposed-statement" value={d.statement} onChange={e=>change("statement",e.target.value)}/>
            <label htmlFor="proposed-why">Why</label><Input.TextArea id="proposed-why" value={d.why} onChange={e=>change("why",e.target.value)}/>
            <label htmlFor="proposed-group">Rule group</label><Input id="proposed-group" value={d.group} onChange={e=>change("group",e.target.value)}/></>}
        </>}
        {d.op==="prepare-promotion"&&<><p>Prepare exact local authority pre/postimage. No Rule written yet.</p><p className="muted">{d.authority?.sha256}</p><label htmlFor="promotion-rule">Stable new Rule ID</label><Input id="promotion-rule" value={d.ruleId} onChange={e=>change("ruleId",e.target.value)}/></>}
        {d.op==="apply-promotion"&&<Alert type="warning" message="Explicit local normative Rule creation. No reusable Context publication or consumer adoption."/>}
        <label htmlFor="knowledge-actor">Actor</label><Input id="knowledge-actor" value={d.actor} onChange={e=>change("actor",e.target.value)}/>
        <label htmlFor="knowledge-rationale">Rationale</label><Input.TextArea id="knowledge-rationale" value={d.rationale} onChange={e=>change("rationale",e.target.value)}/>
      </div>
      <Button type="primary" loading={busy} disabled={!allowed} onClick={()=>void save()}>Save {d.op.includes("promotion")?"promotion":"knowledge record"}</Button>
    </Modal>}
  </main>;
}
