import {ReferenceChooser} from "./chooser";
import {EditorHelp,EditorActions} from "./editor-tools";
import {useEffect,useState} from "react";
import {Alert,Button,Checkbox,Input,Modal,Select,Spin} from "antd";
import {editTopic,readTopicDraft} from "./api";
import type {Node,Query,RuleEditResult,TopicFields,TopicTargetFields} from "./api";

export type TopicDraft={spec:Query;node:Node;create:boolean;reading?:{title:string;condition:string;group:string}};
const emptyTarget=():TopicTargetFields=>({kind:"resource",intent:"required",locator:"",why:null});
const blank=():TopicFields=>({title:"",condition:"",targets:[emptyTarget()]});
const errorText=(e:unknown)=>e instanceof Error?e.message:String(e);

export type ReferenceCopy={owner:string;targets:TopicTargetFields[]};
export function TopicEditor({personal,draft,close,saved,copy,copied}:{
  personal:boolean;draft:TopicDraft;close:()=>void;saved:(r:RuleEditResult)=>void;
  copy:(value:ReferenceCopy|undefined)=>void;copied?:ReferenceCopy;
}){
  const [pick,setPick]=useState<number>();
  const owner=draft.create?draft.node.address:draft.node.owner_occurrence;
  const references=owner&&copied?.owner===owner?copied.targets:undefined;
  const [original,setOriginal]=useState<TopicFields|undefined>(()=>draft.create?{...blank(),...draft.reading}:undefined);
  const [fields,setFields]=useState<TopicFields|undefined>(()=>draft.create?{...blank(),...draft.reading}:undefined);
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
  const cancel=()=>discard?setDiscard(false):dirty?setDiscard(true):close();
  return <Modal open title={draft.create?"Create local Topic":"Edit local Topic"} width={780}
    styles={{body:{maxHeight:"65vh",overflowY:"auto",paddingRight:8}}}
    maskClosable={false} onCancel={cancel} keyboard={!busy&&pick===undefined} closable={false}
    footer={<EditorActions busy={busy} valid={dirty&&valid&&!uncertain} discard={discard} cancel={cancel}
      resume={()=>setDiscard(false)} close={close} save={save} label={draft.create?"Create Topic":"Save Topic"} paused={pick!==undefined}/>}>
    <p className="muted">{draft.node.scope} · {draft.node.label} · {dirty?"Unsaved changes":"Local Topic"}</p>
    <EditorHelp topic/>
    {error&&<Alert type="error" showIcon message={error} description={fields?"Your draft is retained. Copy it before discarding or refreshing.":"Refresh the observation before editing again."}/>}
    {!fields&&!error&&<p role="status"><Spin size="small"/> Loading exact authored Topic…</p>}
    {fields&&<div className="rule-editor">
      <label htmlFor="topic-title">Title</label><Input id="topic-title" disabled={busy} maxLength={1000} value={fields.title} onChange={e=>change(f=>({...f,title:e.target.value}))}/>
      <label htmlFor="topic-group">Group (optional)</label><Input id="topic-group" disabled={busy} maxLength={200} value={fields.group??""} onChange={e=>change(f=>({...f,group:e.target.value}))}/>
      <label htmlFor="topic-condition">When to use</label><Input.TextArea id="topic-condition" disabled={busy} maxLength={16000} autoSize={{minRows:3,maxRows:8}} value={fields.condition} onChange={e=>change(f=>({...f,condition:e.target.value}))}/>
      <h3>References</h3>
      {owner&&pick!==undefined&&fields.targets[pick]&&<ReferenceChooser owner={owner} spec={draft.spec} personal={personal}
        contexts={fields.targets[pick].kind==="context-node"} close={()=>setPick(undefined)} choose={paths=>{
          const current=fields.targets[pick];
          change(f=>({...f,targets:[...f.targets.slice(0,pick),...paths.map(locator=>({...current,locator})),...f.targets.slice(pick+1)]}));
          setPick(undefined);
        }}/>}
      <p className="muted">Choose files or Contexts relative to this Node. Selecting a different file creates a different reference.</p>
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
        <legend><Checkbox checked={selected.includes(i)} onChange={e=>setSelected(e.target.checked?[...selected,i]:selected.filter(j=>j!==i))}>Reference {i+1}</Checkbox></legend>
        <div className="topic-target-controls">
          <Select aria-label={"Reference "+(i+1)+" kind"} disabled={busy} value={target.kind} options={[{value:"resource",label:"File"},{value:"context-node",label:"Context Node"}]} onChange={v=>changeTarget(i,{kind:v,...(v==="context-node"?{why:null}:{})})}/>
          <Select aria-label={"Reference "+(i+1)+" intention"} disabled={busy} value={target.intent} options={[{value:"required",label:"Must read"},{value:"optional",label:"Further reading"}]} onChange={v=>changeTarget(i,{intent:v})}/>
          <Button size="small" disabled={busy||i===0} onClick={()=>move(i,-1)}>Move up</Button>
          <Button size="small" disabled={busy||i===fields.targets.length-1} onClick={()=>move(i,1)}>Move down</Button>
          <Button size="small" disabled={busy||fields.targets.length===1} onClick={()=>change(f=>({...f,targets:f.targets.filter((_,j)=>i!==j)}))}>Remove</Button>
        </div>
        <Button onClick={()=>setPick(i)}>Choose {target.kind==="resource"?"files":"Contexts"}…</Button>
        <label htmlFor={"topic-locator-"+i}>File or Context {i+1}</label><Input id={"topic-locator-"+i} disabled={busy} maxLength={4096} placeholder="docs/guide.md" value={target.locator} onChange={e=>changeTarget(i,{locator:e.target.value})}/>
        {target.kind==="resource"&&<><label htmlFor={"topic-why-"+i}>Why this reference {i+1} · optional</label><Input id={"topic-why-"+i} disabled={busy} maxLength={8000} value={target.why??""} onChange={e=>changeTarget(i,{why:e.target.value||null})}/></>}
      </fieldset>)}
      <Button disabled={busy||fields.targets.length>=100} onClick={()=>change(f=>({...f,targets:[...f.targets,emptyTarget()]}))}>Add reference</Button>
    </div>}
    {busy&&<p role="status" className="muted">Validating all typed entries and references, saving and refreshing…</p>}
  </Modal>;
}
