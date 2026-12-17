import {useEffect,useState} from "react";
import {Alert, Button, Checkbox} from "antd";
import {request} from "./api";
import type {Node, Response} from "./api";

export function RuleClipboard({data,node,loaded,saved}:{
  data:Response;node?:Node;loaded:string[];saved:(data:Response)=>void;
}){
  const [items,setItems]=useState<Node[]>([]);
  const [clip,setClip]=useState<{items:Node[];cut:boolean}>();
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const local=node?.role==="local"&&node.kind==="rule";
  const writable=node&&data.editable_scopes?.includes(node.scope);
  const selection=items.length?items:node?[node]:[];
  useEffect(()=>{
    function shortcut(e:KeyboardEvent){
      if(!node||busy||e.repeat||e.defaultPrevented||!(e.ctrlKey||e.metaKey)||e.altKey||e.shiftKey)return;
      const target=e.target;
      if(!(target instanceof HTMLElement)||!target.closest(".sidebar")||
         target.closest("input,textarea,select,[contenteditable]")||window.getSelection()?.toString())return;
      const key=e.key.toLowerCase();
      if(local&&(key==="c"||(key==="x"&&writable))){
        e.preventDefault();setClip({items:selection,cut:key==="x"});
      }else if(key==="v"&&clip&&writable&&(local||node.role==="current")){
        e.preventDefault();void paste(node);
      }
    }
    document.addEventListener("keydown",shortcut);
    return ()=>document.removeEventListener("keydown",shortcut);
  });
  async function paste(target:Node){
    if(!clip)return;
    setBusy(true);setError("");
    try{
      const result=await request("paste-rules",{observation:data.observation,loaded,address:target.address,
        sources:clip.items.map(n=>n.address),cut:clip.cut});
      saved(result);
    }catch(e){setError(String(e));}
    finally{setBusy(false);}
  }
  if(!node)return null;
  const checked=items.some(n=>n.address===node.address);
  return <div>
    {local&&<>
      <Checkbox checked={checked} onChange={()=>setItems(checked?items.filter(n=>n.address!==node.address):[...items,node])}>Select Rule</Checkbox>
      <Button size="small" onClick={()=>setClip({items:selection,cut:false})}>Copy ({selection.length})</Button>
      {writable&&<Button size="small" title="Move within this Context" onClick={()=>setClip({items:selection,cut:true})}>Cut ({selection.length})</Button>}
    </>}
    {clip&&<p>{clip.cut?"Move within this Context":"Copy as new Rules"} · {clip.items.map(n=>n.label).join(", ")}
      {writable&&(local||node.role==="current")&&<Button loading={busy} onClick={()=>void paste(node)}>{local?"Paste before":"Paste at end"}</Button>}
      <Button onClick={()=>{setClip(undefined);setItems([]);setError("");}}>Clear clipboard</Button>
    </p>}
    {error&&<Alert type="error" message={error}/>}
  </div>;
}
