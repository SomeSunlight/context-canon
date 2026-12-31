import React,{useState} from "react";
import {Alert,Button,Checkbox,Input,Modal,Select,Spin,Tag} from "antd";
import {request} from "./api";
import {ProcessHelp} from "./process-help";

export type Ref={sha256:string;size:number};
type Evidence={path:string;revision:Ref};
export type Attempt={id:string;issue:string;recorded_state:string;freshness:string;brief_revision:string;record:{reviews:{id:string;disposition:string}[]};result:unknown};
type Brief={brief:{revision:string;ready_for_preparation:boolean;inputs:{path:string}[]};markdown:string};
type Issue={spec:{id:string;criteria:string[]};status:string|null;authority:unknown;readiness:{state:string}};
type Draft={op:"prepare"|"submit"|"review"|"close";id:string;actor:string;rationale:string;summary:string;paths:string;questions:string;criteria:boolean[];disposition:"accepted"|"rejected";task:string;preview?:unknown;evidence?:Evidence[]};
const lines=(s:string)=>s.split("\n").map(x=>x.trim()).filter(Boolean);
const err=(e:unknown)=>e instanceof Error?e.message:String(e);

export function TaskPanel({scope,loaded,issue,attempts,brief,editable,workRevision,taskRevision,updated}:{
  scope:string;loaded:string[];issue:Issue;attempts:Attempt[];brief?:Brief;editable:boolean;
  workRevision:Ref|null;taskRevision:Ref|null;updated:()=>void;
}){
  const [d,setD]=useState<Draft>();
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const active=issue.authority===null&&["open","active"].includes(issue.status??"");
  const ready=active&&issue.readiness.state==="ready";
  const accepted=attempts.filter(t=>t.recorded_state==="accepted");
  function start(op:Draft["op"],id:string){
    setError("");setD({op,id,actor:"",rationale:"",summary:"",paths:"",questions:"",
      criteria:issue.spec.criteria.map(()=>false),disposition:"accepted",task:""});
  }
  function change<K extends keyof Draft>(key:K,value:Draft[K]){
    setD(old=>old?{...old,[key]:value,...(["summary","paths","questions","task"].includes(key)?{preview:undefined,evidence:undefined}:{})}:old);
  }
  const base={scope,loaded};
  async function observe(){
    if(!d)return;
    setBusy(true);setError("");
    try{
      if(d.op==="submit"){
        const r=await request("task-result-draft",{...base,identity:d.id,summary:d.summary,evidence_paths:lines(d.paths),unresolved_questions:lines(d.questions)}) as unknown as {result:unknown};
        setD({...d,preview:r.result});
      }else{
        const r=await request("work-evidence-preview",{...base,issue:issue.spec.id,paths:lines(d.paths)}) as unknown as {evidence:Evidence[]};
        setD({...d,evidence:r.evidence});
      }
    }catch(e){setError(err(e));}finally{setBusy(false);}
  }
  async function save(){
    if(!d)return;
    setBusy(true);setError("");
    try{
      let command:Record<string,unknown>;
      const criteria=d.criteria.map(v=>v?"met":"not-met");
      if(d.op==="prepare"){
        if(!brief)throw new Error("Generate exact brief first");
        command={op:"prepare",id:d.id,issue:issue.spec.id,inputs:brief.brief.inputs.map(i=>i.path),brief_revision:brief.brief.revision};
      }else if(d.op==="submit"){command={op:"submit",id:d.id,result:d.preview};}
      else if(d.op==="review"){command={op:"review",id:d.id,criteria,disposition:d.disposition};}
      else{
        const t=accepted.find(t=>t.id===d.task);
        command={op:"close",id:issue.spec.id,criteria,evidence:d.evidence??[],task:t?{id:t.id,review:t.record.reviews[t.record.reviews.length-1].id}:null};
      }
      await request("task-action",{...base,command,expected:d.op==="close"?workRevision:taskRevision,actor:d.actor,rationale:d.rationale});
      setD(undefined);updated();
    }catch(e){setError(err(e));}finally{setBusy(false);}
  }
  return <div className="task-panel">
    <h3>Optional task attempts and closure</h3>
    <p className="muted">Exact prepared input, submitted result and independent review. A recorded review is historical until checked.</p>
    <div className="change-controls">
      <Button disabled={!editable||!ready||!brief?.brief.ready_for_preparation} onClick={()=>start("prepare","T-"+crypto.randomUUID())}>Prepare task from brief</Button>
      <Button disabled={!editable||!ready} onClick={()=>start("close",issue.spec.id)}>Close with evidence</Button>
    </div>
    {attempts.map(t=><section className="change-card" key={t.id}>
      <div className="change-heading"><strong>{t.id}</strong><span><Tag>{t.recorded_state}</Tag><ProcessHelp process="task" state={t.recorded_state}/></span></div>
      <p className="muted">Brief {t.brief_revision.slice(0,12)} · {t.freshness}</p>
      {t.result!==null&&<details><summary>Exact submitted result</summary><pre className="source-view">{JSON.stringify(t.result,null,2)}</pre></details>}
      {t.recorded_state==="prepared"&&<Button disabled={!editable||!ready} onClick={()=>start("submit",t.id)}>Observe and submit result</Button>}
      {t.recorded_state!=="prepared"&&<Button disabled={!editable||!ready} onClick={()=>start("review",t.id)}>Review result</Button>}
    </section>)}
    {d&&<Modal open title={{prepare:"Prepare task",submit:"Submit result",review:"Review result",close:"Close native Issue"}[d.op]} onCancel={()=>{if(!busy)setD(undefined);}} footer={null}>
      {error&&<Alert type="error" message={error}/>}
      {busy&&<p role="status"><Spin size="small"/> Observing exact revisions…</p>}
      <div className="rule-editor">
        {d.op==="prepare"&&<><p>Seal the exact observed brief and selected input bytes. No execution or permission grant.</p><label htmlFor="attempt-id">Attempt ID</label><Input id="attempt-id" value={d.id} onChange={e=>change("id",e.target.value)}/></>}
        {d.op==="submit"&&<>
          <label htmlFor="result-summary">Result summary</label><Input.TextArea id="result-summary" value={d.summary} onChange={e=>change("summary",e.target.value)}/>
          <label htmlFor="task-questions">Unresolved questions (one per line)</label><Input.TextArea id="task-questions" value={d.questions} onChange={e=>change("questions",e.target.value)}/>
        </>}
        {(d.op==="submit"||d.op==="close")&&<>
          {d.op==="close"&&<><p>Explicit closure is separate from review. Grouped imports and artifacts must independently be resolved.</p>
            <label>Evidence basis</label><Select aria-label="Evidence basis" value={d.task} options={[{label:"Manual evidence",value:""},...accepted.map(t=>({label:"Accepted task "+t.id,value:t.id}))]} onChange={v=>change("task",v)}/></>}
          <label htmlFor="task-evidence">Evidence file paths (one per line)</label><Input.TextArea id="task-evidence" value={d.paths} onChange={e=>change("paths",e.target.value)}/>
          <Button loading={busy} disabled={d.op==="submit"?!d.summary.trim()||!lines(d.paths).length:!lines(d.paths).length&&!d.task} onClick={()=>void observe()}>Observe exact evidence</Button>
          {(d.preview!==undefined||d.evidence!==undefined)&&<pre className="source-view">{JSON.stringify(d.preview??d.evidence,null,2)}</pre>}
        </>}
        {(d.op==="review"||d.op==="close")&&<>
          {d.op==="review"&&<><label>Review disposition</label><Select aria-label="Review disposition" value={d.disposition} options={[{label:"Accepted",value:"accepted"},{label:"Rejected",value:"rejected"}]} onChange={v=>change("disposition",v)}/></>}
          <p>Explicit criterion assessment (unchecked = not met)</p>
          {issue.spec.criteria.map((criterion,i)=><Checkbox key={i} checked={d.criteria[i]} onChange={e=>change("criteria",d.criteria.map((v,j)=>j===i?e.target.checked:v))}>{criterion}</Checkbox>)}
        </>}
        <label htmlFor="task-actor">Actor</label><Input id="task-actor" value={d.actor} onChange={e=>change("actor",e.target.value)}/>
        <label htmlFor="task-rationale">Rationale</label><Input.TextArea id="task-rationale" value={d.rationale} onChange={e=>change("rationale",e.target.value)}/>
      </div>
      <Button type="primary" loading={busy} disabled={!d.actor.trim()||!d.rationale.trim()||
        (d.op==="prepare"&&!d.id.trim())||(d.op==="submit"&&d.preview===undefined)||
        (d.op==="review"&&d.disposition==="accepted"&&!d.criteria.every(Boolean))||
        (d.op==="close"&&(!d.criteria.every(Boolean)||(!d.task&&!d.evidence?.length)||(lines(d.paths).length>0&&d.evidence===undefined)))}
        onClick={()=>void save()}>{d.op==="prepare"?"Seal task":d.op==="submit"?"Record result":d.op==="review"?"Record review":"Record closure"}</Button>
    </Modal>}
  </div>;
}
