import {useState} from "react";
import {Alert, Button, Checkbox, Input, Select} from "antd";
import {request} from "./api";
import type {Node, Response} from "./api";

export function Sources({data, selected, choose, open, update}: {
  data: Response; selected:string[]; choose:(items:string[])=>void;
  open:(node:Node)=>void; update:(data:Response)=>void;
}) {
  const [kind,setKind]=useState("local");
  const [location,setLocation]=useState("");
  const [ref,setRef]=useState("HEAD");
  const [pending,setPending]=useState(false);
  const [error,setError]=useState("");
  const [filter,setFilter]=useState("");
  const local=kind==="local";
  async function add(){
    setPending(true);setError("");
    try {
      const url=kind==="official"?"https://github.com/SomeSunlight/context-canon.git":
        kind==="github"?"https://github.com/"+location.trim():location.trim();
      if(local && url.includes("://"))throw Error("Choose a local folder or switch to HTTPS Git.");
      if(!local && !url.startsWith("https://"))throw Error("Use an HTTPS address.");
      const next=await request("sources",{location:url,ref:local?"":ref.trim()});
      update(next);
      setLocation("");
    }catch(e){setError(String(e));}
    finally{setPending(false);}
  }
  const nodes=data.nodes??[];
  function toggle(ids:string[],checked:boolean){
    choose(checked?[...new Set([...selected,...ids])]:selected.filter(id=>!ids.includes(id)));
  }
  return <main className="library">
    <h1>{data.coverage.length?"Library":"Sources"}</h1>
    <details open={!data.coverage.length}>
      <summary>Add a source</summary>
      <p>Inspect a trusted project read-only. Local folders stay offline. Git downloads a private copy at one revision.</p>
      <div className="source-form">
        <Select aria-label="Source type" value={kind} disabled={pending} onChange={setKind}
          options={["Local folder","GitHub","HTTPS Git","Official ContextCanon"].map((label,i)=>({label,value:["local","github","git","official"][i]}))}/>
        {kind!=="official"&&<Input aria-label="Source location" disabled={pending} value={location}
          placeholder={local?"Absolute folder path":kind==="github"?"owner/repository":"HTTPS repository URL without credentials"}
          onChange={e=>setLocation(e.target.value)}/>}
        {!local&&<Input aria-label="Revision" disabled={pending} value={ref} placeholder="Branch, tag or commit" onChange={e=>setRef(e.target.value)}/>}
        <Button type="primary" loading={pending} onClick={()=>void add()}>Add source</Button>
      </div>
      {pending&&<p role="status">{local?"Inspecting local files…":"Fetching and verifying revision…"}</p>}
      {error&&<Alert type="error" message={error}/>}
    </details>
    {!!data.coverage.length&&<>
      <div className="section-heading"><h2>Selection · {selected.length}</h2>
        <Button onClick={()=>choose(nodes.map(n=>n.address))}>Select all</Button>
        <Button onClick={()=>choose([])}>Clear</Button></div>
      <Input.Search aria-label="Filter Library" placeholder="Find projects or Nodes" allowClear onChange={e=>setFilter(e.target.value.toLowerCase())}/>
      {data.coverage.map(c=>{
        const source=data.sources![c.scope];
        const project=nodes.filter(n=>n.scope===c.scope);
        const ids=project.map(n=>n.address);
        const count=ids.filter(id=>selected.includes(id)).length;
        const visible=project.filter(n=>(c.scope+" "+n.label+" "+n.locator).toLowerCase().includes(filter));
        if(filter&&!visible.length)return null;
        return <section key={c.scope} className="workspace">
          <Checkbox disabled={!ids.length} checked={!!count&&count===ids.length} indeterminate={!!count&&count<ids.length}
            onChange={e=>toggle(ids,e.target.checked)}>{c.scope}</Checkbox>
          <p className="muted">{source.location} · {source.mode}</p>
          {c.reason&&<Alert type="warning" message={c.reason}/>}
          <details open={!!filter}><summary>{count} of {ids.length} Nodes selected</summary>
            {source.revision&&<small>Commit {source.revision}</small>}
            {visible.map(n=><div className="workspace-head" key={n.address}>
              <Checkbox aria-label={"Select "+n.label} checked={selected.includes(n.address)} onChange={e=>toggle([n.address],e.target.checked)}/>
              <Button type="link" onClick={()=>open(n)}>{n.label}</Button><small>{n.locator}</small>
            </div>)}
          </details>
        </section>;
      })}
    </>}
  </main>;
}
