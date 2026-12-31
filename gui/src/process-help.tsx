import React,{useState} from "react";
import {Popover,Spin} from "antd";
import {request} from "./api";

type Description={authority:string;current:{meaning:string;next_actions:string[]};descriptive_only:boolean};
export function ProcessHelp({process,state}:{process:string;state:string}){
  const [data,setData]=useState<Description>();
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  const key=process+":"+state;
  const [observed,setObserved]=useState("");
  const content=<div className="process-help">
    {busy&&<Spin size="small"/>}
    {error&&<p role="alert">{error}</p>}
    {data&&observed===key&&<><p><strong>{data.current.meaning}</strong></p>
      <ul>{data.current.next_actions.map(a=><li key={a}>{a}</li>)}</ul>
      <p className="muted">{data.authority}</p><p className="muted">Descriptive only. Domain commands validate actual transitions.</p></>}
  </div>;
  return <Popover trigger="click" title={state.replaceAll("-"," ")} content={content} onOpenChange={async open=>{
    if(!open||busy||observed===key)return;
    setBusy(true);setError("");
    try{setData(await request("guidance",{process,state}) as unknown as Description);setObserved(key);}
    catch(e){setError(e instanceof Error?e.message:String(e));}
    finally{setBusy(false);}
  }}><button className="process-info" type="button" aria-label={"Explain "+process+" "+state}>i</button></Popover>;
}
