import React,{useEffect,useState} from "react";
import {Alert,Button,Checkbox,Empty,Input,Modal,Select,Segmented,Spin,Tag} from "antd";
import {request} from "./api";
import type {Node} from "./api";
import {ProcessHelp} from "./process-help";
import {TaskPanel,type Attempt} from "./task-panel";

type Ref={sha256:string;size:number};
type Provider={kind:string;host:string;repository:string;number:number};
type Spec={id:string;owner:string;title:string;goal:string;criteria:string[];priority:number;paths:string[];prerequisites:string[];links:{kind:string;id:string}[]};
type Issue={spec:Spec;authority:Provider|null;status:string|null;provider_freshness:string|null;observation:{title:string;state:string;updated_at:string}|null;readiness:{state:string;blockers:string[];unknown:string[]}};
type Decision={id:string;owner:string;question:string;options:string[];issues:string[];blocking:boolean;state:string;answer:string|null};
type Row={scope:string;owner:string;kind:"issue"|"decision";id:string;title:string;status:string;readiness:string|null;authority:Provider|null;revision:Ref|null};
type Index={rows:Row[];coverage:{scope:string;availability:string;reason:string|null}[];complete:boolean;page:{count:number;offset:number;limit:number;has_more:boolean};revision:string};
type Records={records:{ledger_revision:Ref|null;issues:Issue[];decisions:Decision[];revision:string};tasks:{ledger_revision:Ref|null;tasks:Attempt[]};editable:boolean;processing:boolean;nodes:string[];markdown:Record<string,string>};
type Brief={brief:{revision:string;ready_for_preparation:boolean;inputs:{path:string}[]};markdown:string};
type Draft={op:string;id:string;owner:string;title:string;goal:string;criteria:string;paths:string;priority:string;prerequisites:string;links:string;providerKind:string;host:string;repo:string;number:string;question:string;options:string;answer:string;blocking:boolean;status:string;actor:string;rationale:string};
const lines=(v:string)=>v.split("\n").map(s=>s.trim()).filter(Boolean);
const errorText=(e:unknown)=>e instanceof Error?e.message:String(e);
const short=(v:string)=>v.slice(0,12);
const providerLabel=(a:Provider)=>a.host+"/"+a.repository+"#"+a.number;
const draft=(op:string,owner:string,id=""):Draft=>({op,id:id||"W-"+crypto.randomUUID(),owner,title:"",goal:"",criteria:"",paths:owner,priority:"50",prerequisites:"",links:"",providerKind:"github",host:"github.com",repo:"",number:"",question:"",options:"",answer:"",blocking:true,status:"",actor:"",rationale:""});
function download(name:string,content:string){
  const a=document.createElement("a"),url=URL.createObjectURL(new Blob([content],{type:"text/markdown;charset=utf-8"}));
  a.href=url;a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
}

export function Work({loaded,contexts,epoch,initialContext}:{loaded:string[];contexts:Node[];epoch:string;initialContext?:string}){
  const [current,setCurrent]=useState(initialContext??"");
  const [term,setTerm]=useState("");
  const [kind,setKind]=useState("all");
  const [decisionState,setDecisionState]=useState("all");
  const [offset,setOffset]=useState(0);
  const [index,setIndex]=useState<Index>();
  const [detailScope,setDetailScope]=useState("");
  const [selected,setSelected]=useState<{kind:"issue"|"decision";id:string}>();
  const [data,setData]=useState<Records>();
  const [error,setError]=useState("");
  const [indexError,setIndexError]=useState("");
  const [refresh,setRefresh]=useState(0);
  const [busy,setBusy]=useState(false);
  const [edit,setEdit]=useState<Draft>();
  const [brief,setBrief]=useState<Brief>();
  const [briefInputs,setBriefInputs]=useState<string>();
  const [projection,setProjection]=useState("state");
  const context=contexts.find(n=>n.address===current&&loaded.includes(n.scope));
  const loadedKey=JSON.stringify(loaded.slice().sort());
  const validCurrent=!current||!!context;
  const indexKey=JSON.stringify({loaded:JSON.parse(loadedKey),...(context?{owner_scope:context.scope,owner_node:context.locator}:{}),term,kind,decision_state:decisionState,offset,limit:100});
  useEffect(()=>{
    setIndex(undefined);setIndexError("");
    if(!validCurrent)return;
    const ctl=new AbortController();
    request("work-index",JSON.parse(indexKey),ctl.signal).then(r=>{if(!ctl.signal.aborted)setIndex(r as unknown as Index);})
      .catch(e=>{if(!ctl.signal.aborted)setIndexError(errorText(e));});
    return()=>ctl.abort();
  },[indexKey,epoch,refresh,validCurrent]);
  useEffect(()=>{
    setData(undefined);setError("");setBrief(undefined);
    if(!detailScope||!loaded.includes(detailScope))return;
    const ctl=new AbortController();
    request("work-records",{scope:detailScope,loaded:JSON.parse(loadedKey)},ctl.signal).then(r=>{if(!ctl.signal.aborted)setData(r as unknown as Records);})
      .catch(e=>{if(!ctl.signal.aborted)setError(errorText(e));});
    return()=>ctl.abort();
  },[detailScope,loadedKey,epoch,refresh]);
  const issue=selected?.kind==="issue"?data?.records.issues.find(i=>i.spec.id===selected.id):undefined;
  const decision=selected?.kind==="decision"?data?.records.decisions.find(d=>d.id===selected.id):undefined;
  function choose(row:Row){setDetailScope(row.scope);setSelected({kind:row.kind,id:row.id});setBrief(undefined);setError("");}
  function setWorkspace(scope:string){setDetailScope(scope);setSelected(undefined);setBrief(undefined);setEdit(undefined);}
  function change<K extends keyof Draft>(key:K,value:Draft[K]){setEdit(d=>d?{...d,[key]:value}:d);}
  async function save(){
    if(!edit||!data?.editable)return;
    const d=edit;setBusy(true);setError("");
    try{
      let command:Record<string,unknown>;
      if(d.op==="create"||d.op==="link-external"||d.op==="revise"){
        const spec={id:d.id,owner:d.owner,title:d.title,goal:d.goal,criteria:lines(d.criteria),priority:Number(d.priority),paths:lines(d.paths),prerequisites:lines(d.prerequisites),
          links:lines(d.links).map(s=>{const i=s.indexOf(":");return {kind:s.slice(0,i),id:s.slice(i+1)};})};
        command={op:d.op,spec,...(d.op==="link-external"?{provider:{kind:d.providerKind,host:d.host,repository:d.repo,number:Number(d.number)}}:{})};
      }else if(d.op==="ask"){
        command={op:d.op,id:d.id,owner:d.owner,question:d.question,options:lines(d.options),issues:[issue!.spec.id],blocking:d.blocking};
      }else if(d.op==="answer"){command={op:d.op,id:d.id,answer:d.answer};}
      else if(d.op==="transition"){command={op:d.op,id:d.id,status:d.status};}
      else{command={op:d.op,id:d.id};}
      const response=await request("work-record-apply",{scope:detailScope,loaded:JSON.parse(loadedKey),expected:data.records.ledger_revision,command,actor:d.actor,rationale:d.rationale});
      setData(response as unknown as Records);
      setSelected({kind:["ask","answer","apply-decision"].includes(d.op)?"decision":"issue",id:d.id});setEdit(undefined);setBrief(undefined);setRefresh(n=>n+1);
    }catch(e){setError(errorText(e));}
    finally{setBusy(false);}
  }
  async function generate(){
    if(!issue||briefInputs===undefined)return;
    setBusy(true);setError("");
    try{const r=await request("task-brief",{scope:detailScope,loaded:JSON.parse(loadedKey),issue:issue.spec.id,inputs:lines(briefInputs)});
      setBrief(r as unknown as Brief);setBriefInputs(undefined);}
    catch(e){setError(errorText(e));}finally{setBusy(false);}
  }
  const createMode=edit&&["create","revise","link-external"].includes(edit.op);
  const workspaceOptions=[...new Set(contexts.filter(n=>loaded.includes(n.scope)).map(n=>n.scope))].sort().map(s=>({label:s,value:s}));
  const availableNodes=contexts.filter(n=>loaded.includes(n.scope));
  return <main className="library changes work-panel">
    <div className="eyebrow">Work · independent authority and continuity</div>
    <h1>Issues &amp; Work</h1>
    <p className="muted">Find Issues and Decisions recorded in your projects. Linked external Issues appear here when recorded. Opening a Git repository does not download its issue tracker.</p>
    <div className="change-controls">
      <Select aria-label="Work view scope" value={current} onChange={v=>{setCurrent(v);setOffset(0);setSelected(undefined);setBrief(undefined);}} options={[{value:"",label:"All loaded Contexts"},...availableNodes.map(n=>({value:n.address,label:n.label+" · "+n.scope}))]}/>
      <Segmented aria-label="Work type" value={kind} onChange={v=>{setKind(v);setOffset(0);}} options={[{label:"All",value:"all"},{label:"Issues",value:"issue"},{label:"Decisions",value:"decision"}]}/>
      {kind==="decision"&&<Select aria-label="Decision state" value={decisionState} onChange={v=>{setDecisionState(v);setOffset(0);}} options={["all","pending","answered","applied"].map(s=>({value:s,label:s}))}/>}
      <Input.Search aria-label="Search work" placeholder="Issue number, ID or text" allowClear onSearch={v=>{setTerm(v.trim());setOffset(0);}}/>
    </div>
    {!validCurrent&&<Alert type="warning" message="Selected Context is outside the loaded scope; choose another explicitly."/>}
    {indexError&&<Alert type="error" message={indexError}/>}
    {!index&&validCurrent&&!indexError&&<p role="status"><Spin size="small"/> Observing selected work records…</p>}
    {index&&<>
      <p className="muted">{index.page.count} matching work object(s) · {index.complete?"Complete within selected scope":"Incomplete coverage"} · Observation {short(index.revision)}</p>
      {index.coverage.filter(c=>c.availability!=="known").map(c=><Alert key={c.scope} type="warning" message={c.scope+": "+c.availability}/>)}
      {!index.rows.length&&<Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="No matching work records in this scope"/>}
      {index.rows.map(r=><button key={JSON.stringify([r.scope,r.kind,r.id])} className="work-result" onClick={()=>choose(r)}>
        <span><strong>{r.authority?"#"+r.authority.number+" · ":""}{r.title}</strong><span className="muted">{r.scope} · {r.owner} · {r.id}</span></span>
        <span><Tag>{r.kind}</Tag><Tag>{r.status}</Tag>{r.readiness&&<Tag>{r.readiness}</Tag>}</span></button>)}
      <div className="pagination"><Button size="small" disabled={!offset} onClick={()=>setOffset(Math.max(0,offset-100))}>Previous</Button><Button size="small" disabled={!index.page.has_more} onClick={()=>setOffset(offset+100)}>Next</Button></div>
    </>}
    <div className="change-controls"><Select aria-label="Work workspace" value={detailScope||undefined} placeholder="Select local workspace" disabled={busy} options={workspaceOptions} onChange={setWorkspace}/>
      <Button disabled={!data?.editable||busy} onClick={()=>setEdit(draft("create",context?.scope===detailScope?context.locator??".":data!.nodes[0]))}>New native Issue</Button>
      <Button disabled={!data?.editable||busy} onClick={()=>setEdit(draft("link-external",context?.scope===detailScope?context.locator??".":data!.nodes[0]))}>Link external Issue</Button></div>
    {error&&<Alert type="error" message={error} description="No automatic retry. Reobserve exact work records before retrying."/>}
    {busy&&<p role="status"><Spin size="small"/> Validating exact work observation…</p>}
    {detailScope&&!data&&!error&&<p role="status">Loading selected workspace work records…</p>}
    {data&&<>
      {!data.editable&&<p className="muted">Read-only workspace; matching explicit processing scope and work write grant required.</p>}
      {issue&&<section className="change-card">
        <h2>{issue.spec.title}</h2><p>{issue.spec.id} · {issue.spec.owner} · <Tag>{issue.status??"external"}</Tag><ProcessHelp process="issue" state={issue.status??"external"}/><Tag>{issue.readiness.state}</Tag><ProcessHelp process="readiness" state={issue.readiness.state}/></p>
        {issue.authority&&<p>Provider authority: {providerLabel(issue.authority)}. Freshness unknown. {issue.observation&&"Last observed "+issue.observation.state+" · "+issue.observation.updated_at}</p>}
        <p>{issue.spec.goal}</p><h3>Acceptance criteria</h3><ul>{issue.spec.criteria.map(c=><li key={c}>{c}</li>)}</ul>
        <p>Declared scope: {issue.spec.paths.join(", ")||"none"} · local priority {issue.spec.priority}</p>
        {!!issue.readiness.blockers.length&&<p>Blockers: {issue.readiness.blockers.join(", ")}</p>}
        {!!issue.readiness.unknown.length&&<p>Unknown prerequisites: {issue.readiness.unknown.join(", ")}</p>}
        <div className="change-controls">
          <Button disabled={!data.editable||busy} onClick={()=>setEdit(draft("ask",issue.spec.owner))}>Ask Decision</Button>
          <Button disabled={!data.processing||busy} onClick={()=>setBriefInputs("")}>Generate task brief</Button>
          <Button disabled={!data.editable||busy||issue.status==="archived"||issue.status==="closed"} onClick={()=>{const s=issue.spec;setEdit({...draft("revise",s.owner,s.id),title:s.title,goal:s.goal,criteria:s.criteria.join("\n"),paths:s.paths.join("\n"),priority:String(s.priority),prerequisites:s.prerequisites.join("\n"),links:s.links.map(l=>l.kind+":"+l.id).join("\n")});}}>Edit local work intent</Button>
          {issue.authority===null&&(issue.status==="open"?["active"]:issue.status==="active"?["open"]:issue.status==="closed"?["open","archived"]:["open"]).map(s=><Button key={s} disabled={!data.editable||busy||(["active","closed"].includes(s)&&issue.readiness.state!=="ready")} onClick={()=>setEdit({...draft("transition",issue.spec.owner,issue.spec.id),status:s})}>Set {s}</Button>)}
        </div>
        {data.records.decisions.filter(d=>d.issues.includes(issue.spec.id)).map(d=><div key={d.id} className="change-compact"><Button type="link" onClick={()=>{setSelected({kind:"decision",id:d.id});setBrief(undefined);}}>{d.question}</Button><Tag>{d.state}</Tag></div>)}
        <TaskPanel key={detailScope+":"+issue.spec.id} scope={detailScope} loaded={loaded} issue={issue} attempts={data.tasks.tasks.filter(t=>t.issue===issue.spec.id)} brief={brief} editable={data.editable} workRevision={data.records.ledger_revision} taskRevision={data.tasks.ledger_revision} updated={()=>{setBrief(undefined);setRefresh(n=>n+1);}}/>
      </section>}
      {decision&&<section className="change-card"><h2>{decision.question}</h2><p>{decision.id} · {decision.owner} · <Tag>{decision.state}</Tag><ProcessHelp process="decision" state={decision.state}/>{decision.blocking&&<Tag>Blocking</Tag>}</p>
        <ul>{decision.options.map(o=><li key={o}>{o}</li>)}</ul>
        {decision.answer&&<p>Answer: {decision.answer}</p>}
        <p>Affected Issues: {decision.issues.join(", ")}</p>
        {decision.state==="pending"&&<Button disabled={!data.editable||busy} onClick={()=>setEdit(draft("answer",decision.owner,decision.id))}>Answer Decision</Button>}
        {decision.state==="answered"&&<Button disabled={!data.editable||busy} onClick={()=>setEdit(draft("apply-decision",decision.owner,decision.id))}>Record application</Button>}
      </section>}
      {brief&&<section className="change-card"><h2>Task / continuation brief</h2><p>Revision {short(brief.brief.revision)} · {brief.brief.ready_for_preparation?"Ready for preparation":"Not ready; continuation only"}</p>
        <Button onClick={()=>download("task-brief.md",brief.markdown)}>Download brief</Button><pre className="source-view">{brief.markdown}</pre></section>}
      <details><summary>Local PLAN / STATE / History projections</summary><Segmented value={projection} onChange={setProjection} options={["plan","state","history"]}/><Button size="small" onClick={()=>download(projection+".md",data.markdown[projection])}>Download projection</Button><pre className="source-view">{data.markdown[projection]}</pre></details>
    </>}
    {edit&&<Modal open title={edit.op==="create"?"New native Issue":edit.op==="ask"?"Ask Decision":edit.op==="link-external"?"Link external Issue":"Record "+edit.op} onCancel={()=>{if(!busy)setEdit(undefined);}} footer={null}>
      {error&&<Alert type="error" message={error}/>}
      <div className="rule-editor">
        {createMode&&<>
          <label htmlFor="work-id">Stable ID</label><Input id="work-id" value={edit.id} disabled={edit.op==="revise"} onChange={e=>change("id",e.target.value)}/>
          <label>Owning Context</label><Select aria-label="Owning Context" value={edit.owner} disabled={edit.op==="revise"} options={(data?.nodes??[]).map(s=>({label:s,value:s}))} onChange={v=>{change("owner",v);change("paths",v);}}/>
          <label htmlFor="work-title">Title</label><Input id="work-title" value={edit.title} onChange={e=>change("title",e.target.value)}/>
          <label htmlFor="work-goal">Goal</label><Input.TextArea id="work-goal" value={edit.goal} onChange={e=>change("goal",e.target.value)}/>
          <label htmlFor="work-criteria">Acceptance criteria (one per line)</label><Input.TextArea id="work-criteria" value={edit.criteria} onChange={e=>change("criteria",e.target.value)}/>
          <label htmlFor="work-paths">Declared scope paths (one per line)</label><Input.TextArea id="work-paths" value={edit.paths} onChange={e=>change("paths",e.target.value)}/>
          <label htmlFor="work-priority">Local priority (0–100)</label><Input id="work-priority" value={edit.priority} onChange={e=>change("priority",e.target.value)}/>
          <label htmlFor="work-deps">Prerequisite IDs (one per line)</label><Input.TextArea id="work-deps" value={edit.prerequisites} onChange={e=>change("prerequisites",e.target.value)}/>
          <label htmlFor="work-links">Work links (import:ID or artifact:ID)</label><Input.TextArea id="work-links" value={edit.links} onChange={e=>change("links",e.target.value)}/>
          {edit.op==="link-external"&&<>
            <label>Provider</label><Select aria-label="Issue provider" value={edit.providerKind} options={[{label:"GitHub",value:"github"},{label:"GitHub Local",value:"github-local"}]} onChange={v=>{change("providerKind",v);change("host",v==="github"?"github.com":"github.local");}}/>
            <label htmlFor="work-host">Host</label><Input id="work-host" value={edit.host} onChange={e=>change("host",e.target.value)}/>
            <label htmlFor="work-repo">Repository</label><Input id="work-repo" value={edit.repo} onChange={e=>change("repo",e.target.value)}/>
            <label htmlFor="work-number">Issue number</label><Input id="work-number" value={edit.number} onChange={e=>change("number",e.target.value)}/>
          </>}
        </>}
        {edit.op==="ask"&&<><label htmlFor="work-question">Question</label><Input.TextArea id="work-question" value={edit.question} onChange={e=>change("question",e.target.value)}/>
          <label htmlFor="work-options">Options (one per line)</label><Input.TextArea id="work-options" value={edit.options} onChange={e=>change("options",e.target.value)}/>
          <Checkbox checked={edit.blocking} onChange={e=>change("blocking",e.target.checked)}>Blocking Decision</Checkbox></>}
        {edit.op==="answer"&&<><label htmlFor="work-answer">Answer</label><Input.TextArea id="work-answer" value={edit.answer} onChange={e=>change("answer",e.target.value)}/></>}
        {edit.op==="transition"&&<p>Explicit native Issue transition to {edit.status}. No automatic result acceptance.</p>}
        {edit.op==="apply-decision"&&<p>Record that the answered Decision was applied. This does not perform any project edit.</p>}
        <label htmlFor="work-editor-actor">Actor</label><Input id="work-editor-actor" value={edit.actor} onChange={e=>change("actor",e.target.value)}/>
        <label htmlFor="work-editor-rationale">Rationale</label><Input.TextArea id="work-editor-rationale" value={edit.rationale} onChange={e=>change("rationale",e.target.value)}/>
      </div>
      <Button type="primary" loading={busy} disabled={!edit.actor.trim()||!edit.rationale.trim()} onClick={()=>void save()}>Save work record</Button>
    </Modal>}
    {briefInputs!==undefined&&<Modal open title="Generate task brief" onCancel={()=>{if(!busy)setBriefInputs(undefined);}} footer={null}>
      {error&&<Alert type="error" message={error}/>}
      <p>Fresh shared Context/work observation; optional explicit file inputs, no directory scan or permissions.</p>
      <label htmlFor="brief-inputs">Ordered input paths (one per line)</label><Input.TextArea id="brief-inputs" value={briefInputs} onChange={e=>setBriefInputs(e.target.value)}/>
      <Button type="primary" loading={busy} onClick={()=>void generate()}>Observe and generate</Button>
    </Modal>}
  </main>;
}
