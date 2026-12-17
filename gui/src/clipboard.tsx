import {useState} from "react";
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
  if(!node)return null;
  const local=node.role==="local"&&node.kind==="rule";
  const writable=data.editable_scopes?.includes(node.scope);
  const checked=items.some(n=>n.address===node.address);
  const selection=items.length?items:[node];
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
