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
          <Project scope={c.scope} data={data} update={update}/>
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

type Review={revision:string;nodes?:string[];warnings?:string[];changes?:string[]};
function Project({scope,data,update}:{scope:string;data:Response;update:(data:Response)=>void}){
  const [name,setName]=useState("");
  const [destination,setDestination]=useState("");
  const [pending,setPending]=useState(false);
  const [error,setError]=useState("");
  const [plan,setPlan]=useState("");
  const [review,setReview]=useState<Review>();
  const [operation,setOperation]=useState("");
  const source=data.sources![scope];

  const empty=source.mode==="Empty folder";
  const upgrade=source.mode==="Markdown · read only";
  async function run(action:string,revision?:string){
    setError("");setPending(true);
    try{
      const result=await request("project",{scope,action,name,destination,revision});
      if(action==="onboard")setPlan((result as unknown as {plan:string}).plan);
      else if(!revision&&action!=="edit"){
        setReview(result as unknown as Review);setOperation(action);
      }else{setReview(undefined);update(result);}
    }catch(e){setError(String(e));}
    finally{setPending(false);}
  }
  return <details><summary>{empty?"Create Context":upgrade?"Upgrade project":source.mode==="Onboarding required"?"Onboarding":"Project actions"}</summary>
    {pending&&<p role="status">Verifying project…</p>}
    {error&&<Alert type="error" message={error}/>}
    <fieldset disabled={pending} className="source-form">
      {!source.runtime&&<Button onClick={()=>void run("forget")}>Remove from Library only</Button>}
      {source.revision?<p>Cached files remain in your private profile.</p>:source.mode==="Recovery required"?
      <Button onClick={()=>void run("recover")}>Recover interrupted write from this profile</Button>:review?<><p>{operation==="review"?(empty?"Create YAML and a verified checkpoint in this empty folder?":"Write the reviewed snapshot as a separate project with YAML authority and a verified checkpoint?"):(operation==="cleanup"?"Retire these verified projections?":"Restore these compatibility files?")}</p>
        <ul>{(review.nodes??review.changes??[]).map(path=><li key={path}>{path}</li>)}</ul>
        {review.warnings?.map((warning,i)=><p key={i}>{warning}</p>)}
        {upgrade&&<><p>The copy includes untracked files and excludes Git metadata. Keep the original for recovery.</p>
          <Input placeholder="New private folder (absolute path)" value={destination} onChange={e=>setDestination(e.target.value)}/></>}
        <Button type="primary" onClick={()=>void run(operation==="review"?"apply":operation,review.revision)}>Apply reviewed changes</Button>
        <Button onClick={()=>setReview(undefined)}>Cancel</Button>
      </>:empty||upgrade?<>{empty&&<Input placeholder="Context name" value={name} onChange={e=>setName(e.target.value)}/>}
        <Button onClick={()=>void run("review")}>Review {empty?"creation":"upgrade"}</Button></>:
      source.mode==="YAML"?<>
        <p>Editing saves local YAML and checkpoints. Refresh or restart to revoke access.</p>
        <Button disabled={data.editable_scopes?.includes(scope)} onClick={()=>void run("edit")}>Enable editing for this session</Button>
        <Button onClick={()=>void run("cleanup")}>Review projection cleanup</Button>
        <Button onClick={()=>void run("restore")}>Review projection recovery</Button>
      </>:source.mode==="Onboarding required"?<>
        <p>Initialize the reviewed Markdown workflow in this local Git root. This writes onboarding files and Git policy.</p>
        {plan?<p>Continue with Step 01 in {plan}</p>:<Button onClick={()=>void run("onboard")}>Initialize onboarding</Button>}
      </>:<p>Resolve the diagnostic above and refresh.</p>}
    </fieldset>
  </details>;
}
