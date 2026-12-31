import React,{useEffect,useRef,useState} from "react";
import {Alert,Button,Empty,Input,Modal,Select,Spin,Tag} from "antd";
import {request} from "./api";
import {ProcessHelp} from "./process-help";

type Ref={sha256:string;size:number};
type ImportRow={consumer:{path:string;node_id:string};provider_id:string;relationship:string;state:string;version_conflict:boolean;finding_id:string|null;observation:string;changes:{kind:string;id:string;change:string}[]};
type History={id:string;state:string;disposition:string|null;group:string|null;first:ImportRow;implementation:string};
type Endpoint={state:string;revision:Ref|null};
type Artifact={spec:{id:string;title:string;dependent:string;relation:string;owner:string};current:{source:Endpoint;dependent:Endpoint};status:string;finding:string;source_changed:boolean|null;dependent_changed:boolean|null;review_count:number};
type Work={owner:string;revision:string;coverage:string;complete:boolean;imports:{ledger_revision:Ref|null;stale:boolean;last_observation:string|null;current:ImportRow[];findings:History[]};artifacts:{ledger_revision:Ref|null;tracks:Artifact[]}|null;artifact_error:string|null};
type Payload={work:Work;markdown:string};
type Registration={id:string;owner:string;title:string;sourceKind:"file"|"rule";sourcePath:string;origin:string;rule:string;dependent:string;relation:string};
type Review={disposition:string;actor:string;rationale:string;group:string};
const err=(e:unknown)=>e instanceof Error?e.message:String(e);
const short=(r:string|null|undefined)=>r?.slice(0,12)??"unknown";
const label=(s:string)=>s.replaceAll("-"," ");
const color=(s:string)=>s==="exact"||s==="compliant"||s.startsWith("accepted-")?"green":s==="review-required"||s==="needs-change"||s==="pending"?"orange":"default";
const tag=(s:string)=><Tag color={color(s)}>{label(s)}</Tag>;
const change=(v:boolean|null)=>v===null?"not confirmed":v?"changed":"unchanged";

function ReviewFields({review,setReview,choices,group=false}:{review:Review;setReview:(r:Review)=>void;choices:string[];group?:boolean}){
  return <div className="rule-editor">
    <label>Disposition</label><Select aria-label="Disposition" value={review.disposition} onChange={v=>setReview({...review,disposition:v})} options={choices.map(s=>({label:label(s),value:s}))}/>
    <label htmlFor="work-actor">Actor</label><Input id="work-actor" value={review.actor} onChange={e=>setReview({...review,actor:e.target.value})}/>
    <label htmlFor="work-rationale">Rationale</label><Input.TextArea id="work-rationale" value={review.rationale} onChange={e=>setReview({...review,rationale:e.target.value})}/>
    {group&&<><label htmlFor="work-group">Optional work group</label><Input id="work-group" value={review.group} onChange={e=>setReview({...review,group:e.target.value})}/></>}
  </div>;
}

export function Changes({scopes,writable,nodes,epoch}:{scopes:string[];writable:string[];nodes:Record<string,string[]>;epoch:string}){
  const [owner,setOwner]=useState<string>(()=>scopes[0]??"");
  const [data,setData]=useState<Payload>();
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const [decision,setDecision]=useState<ImportRow>();
  const [assessment,setAssessment]=useState<Artifact>();
  const [registration,setRegistration]=useState<Registration>();
  const [review,setReview]=useState<Review>({disposition:"plan-review",actor:"",rationale:"",group:""});
  const generation=useRef(0);
  const permitted=writable.includes(owner);
  async function load(operation="work-status",body:Record<string,unknown>={}){
    if(!owner)return undefined;
    const ticket=++generation.current;
    setBusy(true);setError("");
    try{
      const response=await request(operation,{owner,...body}) as unknown as Payload;
      if(ticket!==generation.current)return undefined;
      setData(response);return response;
    }catch(e){if(ticket===generation.current)setError(err(e));return undefined;}
    finally{if(ticket===generation.current)setBusy(false);}
  }
  useEffect(()=>{setData(undefined);setDecision(undefined);setAssessment(undefined);setRegistration(undefined);void load();return()=>{generation.current++;};},[owner,epoch]);
  if(!scopes.length)return <main className="library"><h1>Changes</h1><Alert type="info" message="No projects set up for change review" description={<>
    <p>Changes compares accepted versions with proposed updates. Checking Nodes in Library only changes what you see in Workspace.</p>
    <p>To review updates, start a session with an explicit list of projects to compare. No projects have been changed.</p>
    <details><summary>Setup for advanced users</summary><code>contextcanon gui --processing-manifest PATH</code><p>Use a loaded-workspaces manifest with the projects to inspect. Write access requires a separate grant.</p></details>
    <Button onClick={()=>{location.hash="/library";}}>Back to Library</Button></>}/></main>;
  const work=data?.work.owner===owner?data.work:undefined;
  const ready=!!work&&!busy&&!error;
  function startReview(disposition:string,group=""){setReview({disposition,actor:"",rationale:"",group});}
  const validReview=!!review.actor.trim()&&!!review.rationale.trim();
  return <main className="library changes">
    <div className="eyebrow">Change Management · explicit processing scope</div>
    <h1>Changes</h1>
    <p className="muted">Context adoption and artifact implementation are independent. Personal Library selection does not define processing coverage.</p>
    <div className="change-controls"><Select aria-label="Processing owner" value={owner} disabled={busy} onChange={setOwner} options={scopes.map(s=>({label:s,value:s}))}/>
      <Button onClick={()=>void load()} loading={busy}>Observe changes</Button>
      <Button type="primary" disabled={!permitted||!ready||work!.coverage!=="known"||!work!.artifacts} onClick={()=>void load("work-record",{imports:work!.imports.ledger_revision,artifacts:work!.artifacts!.ledger_revision})}>Record reconciliation</Button>
    </div>
    {!permitted&&<p className="muted">Read-only. Work record writes require a separate launch grant.</p>}
    {error&&<Alert type="error" message={error} description="Previous observation may be stale. Observe changes before retrying."/>}
    {busy&&<p role="status"><Spin size="small"/> Observing declared scope and exact revisions…</p>}
    {work&&<>
      <div className="change-summary">
        {tag(work.coverage)} {work.complete?"Complete within declared scope":"Incomplete coverage"}
        <span> · Observation {short(work.revision)}</span>
        {work.imports.stale&&<Tag color="orange">Unrecorded or changed observation</Tag>}
      </div>
      <h2>Incoming Context changes</h2>
      {work.imports.current.filter(r=>r.state==="review-required").length===0&&<p className="muted">No observed relevant import changes requiring review.</p>}
      {work.imports.current.filter(r=>r.state==="review-required").map(r=>{
        const saved=work.imports.findings.find(f=>f.id===r.finding_id);
        return <section className="change-card" key={r.finding_id}>
          <div className="change-heading"><strong>{r.consumer.path} · {r.relationship}</strong><span>{tag(r.state)}<ProcessHelp process="import" state={r.state}/></span></div>
          <p>Source: {r.provider_id}</p>
          {r.version_conflict&&<Alert type="warning" message="Provider version reused with different bytes; advance version before acceptance."/>}
          <ul>{r.changes.map((ch,i)=><li key={i}>{label(ch.change)} {ch.kind}: {ch.id}</li>)}</ul>
          <p className="muted">Finding {short(r.finding_id)} · {saved?.disposition?label(saved.disposition):"undecided"}{saved?.group?" · "+saved.group:""} · implementation not assessed</p>
          <Button size="small" disabled={!permitted||!ready||work.imports.stale||!saved||!work.imports.ledger_revision} onClick={()=>{startReview("plan-review",saved?.group??"");setDecision(r);}}>Record disposition</Button>
        </section>;
      })}
      <details><summary>All direct imports ({work.imports.current.length})</summary>
        {work.imports.current.map((r,i)=><div className="change-compact" key={i}><span>{r.consumer.path} · {r.provider_id}</span>{tag(r.state)}</div>)}</details>
      <h2>Artifact Tracker</h2>
      <Button disabled={!permitted||!ready||!work.artifacts} onClick={()=>setRegistration({id:"A-"+crypto.randomUUID(),owner:nodes[owner]?.[0]??"",title:"",sourceKind:"file",sourcePath:"",origin:"",rule:"",dependent:"",relation:"implements"})}>Register artifact relationship</Button>
      {work.artifact_error&&<Alert type="warning" message={work.artifact_error}/>}
      {work.artifacts&&!work.artifacts.tracks.length&&<Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="No explicitly registered artifact relationships in this owner"/>}
      {work.artifacts?.tracks.map(r=><section className="change-card" key={r.spec.id}>
        <div className="change-heading"><strong>{r.spec.title}</strong><span>{tag(r.status)}<ProcessHelp process="artifact" state={r.status}/></span></div>
        <p>{r.spec.relation} · {r.spec.dependent}</p>
        <div className="change-compact"><span>Source revision {short(r.current.source.revision?.sha256)} ({r.current.source.state})</span><Tag>{change(r.source_changed)}</Tag></div>
        <div className="change-compact"><span>Dependent revision {short(r.current.dependent.revision?.sha256)} ({r.current.dependent.state})</span><Tag>{change(r.dependent_changed)}</Tag></div>
        <p className="muted">{r.review_count} explicit assessment(s). Context acceptance does not prove compliance.</p>
        <Button size="small" disabled={!permitted||!ready||!r.current.source.revision||!r.current.dependent.revision} onClick={()=>{startReview("needs-change");setAssessment(r);}}>Assess artifact</Button>
      </section>)}
      <details><summary>Finding history ({work.imports.findings.length})</summary>{work.imports.findings.map(f=><div className="change-compact" key={f.id}>
        <span>{f.first.consumer.path} · {short(f.id)} · {f.disposition?label(f.disposition):"undecided"} {f.group??""}</span>{tag(f.state)}</div>)}</details>
      <details><summary>Exact local Markdown projection</summary><pre className="source-view">{data!.markdown}</pre>
        <Button onClick={()=>{const a=document.createElement("a");const url=URL.createObjectURL(new Blob([data!.markdown],{type:"text/markdown;charset=utf-8"}));a.href=url;a.download="work-status.md";document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);}}>Download work status</Button></details>
    </>}
    {decision&&work&&<Modal open title="Record finding disposition" onCancel={()=>setDecision(undefined)} footer={null}>
      <p>Local work decision only; does not accept a Context or verify an artifact.</p>
      {error&&<Alert type="error" message={error}/>}
      <ReviewFields review={review} setReview={setReview} choices={["plan-review","defer","dismiss","reopen"]} group/>
      <Button type="primary" loading={busy} disabled={!validReview||!permitted} onClick={async()=>{const result=await load("work-decide",{imports:work.imports.ledger_revision,finding:decision.finding_id,observation:decision.observation,disposition:review.disposition,actor:review.actor,rationale:review.rationale,group:review.group.trim()||null});if(result)setDecision(undefined);}}>Save disposition</Button>
    </Modal>}
    {assessment&&work?.artifacts&&<Modal open title="Assess artifact" onCancel={()=>setAssessment(undefined)} footer={null}>
      <p>Explicit assessment of this exact source and dependent revision. The current dependent file is retained as evidence. Use the CLI for separate evidence files.</p>
      <p className="muted">{assessment.spec.dependent} · {short(assessment.current.dependent.revision?.sha256)}</p>
      {error&&<Alert type="error" message={error}/>}
      <ReviewFields review={review} setReview={setReview} choices={["needs-change","compliant","inapplicable"]}/>
      <Button type="primary" loading={busy} disabled={!validReview||!permitted} onClick={async()=>{const result=await load("work-assess-artifact",{artifacts:work.artifacts!.ledger_revision,identity:assessment.spec.id,finding:assessment.finding,disposition:review.disposition,actor:review.actor,rationale:review.rationale,evidence_path:assessment.spec.dependent,evidence:assessment.current.dependent.revision});if(result)setAssessment(undefined);}}>Save assessment</Button>
    </Modal>}
    {registration&&work?.artifacts&&<Modal open title="Register artifact relationship" onCancel={()=>setRegistration(undefined)} footer={null}>
      <p>Explicitly relate existing authored files or a Rule. No file edits or inferred compliance.</p>
      {error&&<Alert type="error" message={error}/>}
      <div className="rule-editor">
        <label htmlFor="artifact-title">Title</label><Input id="artifact-title" value={registration.title} onChange={e=>setRegistration({...registration,title:e.target.value})}/>
        <label>Owning Context path</label><Select aria-label="Owning Context path" value={registration.owner} onChange={v=>setRegistration({...registration,owner:v})} options={(nodes[owner]??[]).map(s=>({label:s,value:s}))}/>
        <label>Relationship</label><Select aria-label="Relationship" value={registration.relation} onChange={v=>setRegistration({...registration,relation:v})} options={["implements","verifies","depends-on","derived-from"].map(s=>({label:s,value:s}))}/>
        <label>Source kind</label><Select aria-label="Source kind" value={registration.sourceKind} onChange={v=>setRegistration({...registration,sourceKind:v})} options={[{label:"File",value:"file"},{label:"Effective Rule",value:"rule"}]}/>
        {registration.sourceKind==="file"?<><label htmlFor="artifact-source">Source file (repo-relative)</label><Input id="artifact-source" value={registration.sourcePath} onChange={e=>setRegistration({...registration,sourcePath:e.target.value})}/></>:<>
          <label htmlFor="artifact-origin">Origin Node ID</label><Input id="artifact-origin" value={registration.origin} onChange={e=>setRegistration({...registration,origin:e.target.value})}/>
          <label htmlFor="artifact-rule">Rule ID</label><Input id="artifact-rule" value={registration.rule} onChange={e=>setRegistration({...registration,rule:e.target.value})}/></>}
        <label htmlFor="artifact-dependent">Dependent file (repo-relative)</label><Input id="artifact-dependent" value={registration.dependent} onChange={e=>setRegistration({...registration,dependent:e.target.value})}/>
      </div>
      <Button type="primary" loading={busy} disabled={!registration.title.trim()||!registration.owner||!registration.dependent.trim()||(registration.sourceKind==="file"?!registration.sourcePath.trim():!registration.origin.trim()||!registration.rule.trim())||!permitted} onClick={async()=>{const spec={id:registration.id,owner:registration.owner,title:registration.title,relation:registration.relation,dependent:registration.dependent,source:registration.sourceKind==="file"?{kind:"file",path:registration.sourcePath}:{kind:"rule",origin:registration.origin,rule:registration.rule}};const result=await load("work-register-artifact",{artifacts:work.artifacts!.ledger_revision,spec});if(result)setRegistration(undefined);}}>Save relationship</Button>
    </Modal>}
  </main>;
}
