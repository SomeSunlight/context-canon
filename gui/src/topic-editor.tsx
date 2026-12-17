import {useEffect,useState} from "react";
import {Alert,Button,Checkbox,Input,Modal,Select,Spin} from "antd";
import {editTopic,readTopicDraft} from "./api";
import type {Node,Query,RuleEditResult,TopicFields,TopicTargetFields} from "./api";

export type TopicDraft={spec:Query;node:Node;create:boolean};
const emptyTarget=():TopicTargetFields=>({kind:"resource",intent:"required",locator:"",why:null});
const blank=():TopicFields=>({title:"",condition:"",targets:[emptyTarget()]});
const errorText=(e:unknown)=>e instanceof Error?e.message:String(e);

export type ReferenceCopy={owner:string;targets:TopicTargetFields[]};
export function TopicEditor({draft,close,saved,copy,copied}:{
  draft:TopicDraft;close:()=>void;saved:(r:RuleEditResult)=>void;
  copy:(value:ReferenceCopy|undefined)=>void;copied?:ReferenceCopy;
}){
  const owner=draft.create?draft.node.address:draft.node.owner_occurrence;
  const references=owner&&copied?.owner===owner?copied.targets:undefined;
  const [original,setOriginal]=useState<TopicFields|undefined>(()=>draft.create?blank():undefined);
  const [fields,setFields]=useState<TopicFields|undefined>(()=>draft.create?blank():undefined);
  const [selected,setSelected]=useState<number[]>([]);
  const [cut,setCut]=useState<TopicTargetFields[]>();
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const [discard,setDiscard]=useState(false);
  const [uncertain,setUncertain]=useState(false);
  useEffect(()=>{
    if(draft.create)return;
    const abort=new AbortController();
    readTopicDraft(draft.spec,abort.signal).then(value=>{
      if(!abort.signal.aborted){setOriginal(value);setFields(value);}
    }).catch(e=>{if(!abort.signal.aborted)setError(errorText(e));});
    return ()=>abort.abort();
  },[draft]);
  const dirty=!!fields&&JSON.stringify(original)!==JSON.stringify(fields);
  const valid=!!fields&&!!fields.title.trim()&&!!fields.condition.trim()&&fields.targets.length>0&&fields.targets.length<=100&&fields.targets.every(t=>!!t.locator.trim()&&(t.why===null||!!t.why.trim()));
  useEffect(()=>{
    const warn=(e:BeforeUnloadEvent)=>{if(dirty||busy){e.preventDefault();e.returnValue="";}};
    window.addEventListener("beforeunload",warn);
    return ()=>window.removeEventListener("beforeunload",warn);
  },[dirty,busy]);
  const change=(update:(f:TopicFields)=>TopicFields)=>{setFields(f=>f?update(f):f);setDiscard(false);setSelected([]);setCut(undefined);};
  const changeTarget=(i:number,patch:Partial<TopicTargetFields>)=>change(f=>({...f,targets:f.targets.map((t,j)=>j===i?{...t,...patch}:t)}));
  const move=(i:number,delta:number)=>change(f=>{
    const targets=f.targets.slice();
    [targets[i],targets[i+delta]]=[targets[i+delta],targets[i]];
    return {...f,targets};
  });
  const save=async()=>{
    if(!fields)return;
    setBusy(true);setError("");setDiscard(false);
    try{saved(await editTopic(draft.spec,fields,draft.create));}
    catch(e){const msg=errorText(e);setError(msg);if(msg.startsWith("Save not confirmed"))setUncertain(true);}
    finally{setBusy(false);}
  };
  return <Modal open title={draft.create?"Create local Topic":"Edit local Topic"} width={780} maskClosable={false} keyboard={false} closable={false}
    footer={<div className="editor-actions"><Button disabled={busy} onClick={()=>dirty?setDiscard(true):close()}>Cancel</Button>
      <Button type="primary" loading={busy} disabled={!dirty||!valid||uncertain||discard} onClick={()=>void save()}>{draft.create?"Create Topic":"Save Topic"}</Button></div>}>
    <p className="muted">{draft.node.scope} · {draft.node.label}. Author local Topic conditions and ordered targets. No acceptance or publication.</p>
    {error&&<Alert type="error" showIcon message={error} description={fields?"Your draft is retained. Copy it before discarding or refreshing.":"Refresh the observation before editing again."}/>}
    {discard&&<Alert type="warning" message="Discard unsaved edits?" action={<Button danger size="small" onClick={close}>Discard draft</Button>}/>}
    {!fields&&!error&&<p role="status"><Spin size="small"/> Loading exact authored Topic…</p>}
    {fields&&<div className="rule-editor">
      <label htmlFor="topic-title">Title</label><Input id="topic-title" disabled={busy} maxLength={1000} value={fields.title} onChange={e=>change(f=>({...f,title:e.target.value}))}/>
      <label htmlFor="topic-condition">When to use</label><Input.TextArea id="topic-condition" disabled={busy} maxLength={16000} autoSize={{minRows:3,maxRows:8}} value={fields.condition} onChange={e=>change(f=>({...f,condition:e.target.value}))}/>
      <h3>Targets</h3>
      <p className="muted">Use Node-relative source paths, not compiled package paths. Required targets must be read when the Topic applies. A changed Resource locator selects a different target; use reviewed relocation for a rename.</p>
      <Button disabled={!selected.length||busy||!owner} onClick={()=>{
        if(owner)copy({owner,targets:fields.targets.filter((_,i)=>selected.includes(i))});
        setCut(undefined);
      }}>Copy references</Button>
      <Button disabled={!selected.length||busy} onClick={()=>{
        copy(undefined);setCut(fields.targets.filter((_,i)=>selected.includes(i)));
      }}>Cut references</Button>
      {(cut||references)&&<>
        <Button disabled={busy} onClick={()=>{
          const keep=fields.targets.filter(t=>!cut?.includes(t));
          const targets=cut??references??[];
          change(f=>({...f,targets:[...(keep.length===1&&!keep[0].locator&&!cut?[]:keep),...targets.map(t=>({...t}))]}));
          copy(undefined);
        }}>Paste at end</Button>
        <p className="muted">{cut?"Move within this draft. Save to confirm.":"Paste here or in another Topic of this Context."}</p>
      </>}
      {fields.targets.map((target,i)=><fieldset className="topic-target" key={i} disabled={busy}>
        <legend><Checkbox checked={selected.includes(i)} onChange={e=>setSelected(e.target.checked?[...selected,i]:selected.filter(j=>j!==i))}>Target {i+1}</Checkbox></legend>
        <div className="topic-target-controls">
          <Select aria-label={"Target "+(i+1)+" kind"} disabled={busy} value={target.kind} options={[{value:"resource",label:"Resource"},{value:"context-node",label:"Context Node"}]} onChange={v=>changeTarget(i,{kind:v,...(v==="context-node"?{why:null}:{})})}/>
          <Select aria-label={"Target "+(i+1)+" intention"} disabled={busy} value={target.intent} options={[{value:"required",label:"Required"},{value:"optional",label:"Optional"}]} onChange={v=>changeTarget(i,{intent:v})}/>
          <Button size="small" disabled={busy||i===0} onClick={()=>move(i,-1)}>Move up</Button>
          <Button size="small" disabled={busy||i===fields.targets.length-1} onClick={()=>move(i,1)}>Move down</Button>
          <Button size="small" disabled={busy||fields.targets.length===1} onClick={()=>change(f=>({...f,targets:f.targets.filter((_,j)=>i!==j)}))}>Remove</Button>
        </div>
        <label htmlFor={"topic-locator-"+i}>Source locator {i+1}</label><Input id={"topic-locator-"+i} disabled={busy} maxLength={4096} placeholder="docs/guide.md" value={target.locator} onChange={e=>changeTarget(i,{locator:e.target.value})}/>
        {target.kind==="resource"&&<><label htmlFor={"topic-why-"+i}>Resource Why {i+1} · optional</label><Input id={"topic-why-"+i} disabled={busy} maxLength={8000} value={target.why??""} onChange={e=>changeTarget(i,{why:e.target.value||null})}/></>}
      </fieldset>)}
      <Button disabled={busy||fields.targets.length>=100} onClick={()=>change(f=>({...f,targets:[...f.targets,emptyTarget()]}))}>Add target</Button>
    </div>}
    {busy&&<p role="status" className="muted">Validating all typed authorities and targets, saving and refreshing…</p>}
  </Modal>;
}
