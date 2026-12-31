import {FolderChooser} from "./chooser";
import {useState} from "react";
import {Alert, Button, Checkbox, Input, Select, Popover, Spin} from "antd";
import {request} from "./api";
import type {Node, Response} from "./api";

export function Sources({data, selected, choose, open, update, workspace}: {
  data: Response; selected:string[]; choose:(items:string[])=>void;
  open:(node:Node)=>void; update:(data:Response)=>void; workspace:()=>void;
}) {
  const [kind,setKind]=useState("local");
  const [location,setLocation]=useState("");
  const [ref,setRef]=useState("HEAD");
  const [pending,setPending]=useState(false);
  const [error,setError]=useState("");
  const [filter,setFilter]=useState("");
  const [picker,setPicker]=useState(false);
  const [picking,setPicking]=useState(false);
  async function browse(){
    setPicking(true);setError("");
    try{
      const result=await request("choose-folder",{}) as unknown as {path:string};
      if(result.path)setLocation(result.path);
    }catch{setPicker(true);}
    finally{setPicking(false);}
  }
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
  return <main className="library personal">
    {picker&&<FolderChooser close={()=>setPicker(false)} choose={path=>{setLocation(path);setPicker(false);}}/>}
    <div className="library-title"><div>
      <h1>{data.coverage.length?"Library":"Sources"}</h1>
      <p>{data.coverage.length?"Check projects or individual Nodes to view them together.":"Choose where to look for your projects."}</p>
    </div>
    {!!data.coverage.length&&<Button type="primary" size="large" disabled={!selected.length} onClick={workspace}>
      Open workspace ({selected.length})
    </Button>}</div>
    <details open={!data.coverage.length}>
      <summary>Add a source</summary>
      <p>Inspect a trusted project read-only. Local folders stay offline. Git downloads a private copy at one revision.</p>
      <div className="source-form">
        <label htmlFor="source-type">Source type</label>
        <Select id="source-type" aria-label="Source type" value={kind} disabled={pending||picking} onChange={setKind}
          options={["Local folder","GitHub","HTTPS Git","Official ContextCanon"].map((label,i)=>({label,value:["local","github","git","official"][i]}))}/>
        {kind!=="official"&&<><label htmlFor="source-location">{local?"Folder on this computer":kind==="github"?"GitHub owner and repository":"Repository URL"}</label>
        <div className="folder-line"><Input id="source-location" aria-label="Source location" disabled={pending||picking} value={location}
          placeholder={local?"Absolute folder path":kind==="github"?"owner/repository":"HTTPS repository URL without credentials"}
          onChange={e=>setLocation(e.target.value)}/>
        {local&&<Button loading={picking} disabled={pending} onClick={()=>void browse()}>Browse…</Button>}{local&&<Button title="Browse server folders without a desktop" onClick={()=>setPicker(true)}>Folders</Button>}</div></>}
        {!local&&<><label htmlFor="source-ref">Branch, tag or commit</label><Input id="source-ref" aria-label="Revision" disabled={pending} value={ref} placeholder="Branch, tag or commit" onChange={e=>setRef(e.target.value)}/></>}
        <Button type={data.coverage.length?"default":"primary"} disabled={picking||(!location.trim()&&kind!=="official")} loading={pending} onClick={()=>void add()}>Add source</Button>
      </div>
      {pending&&<p role="status">{local?"Inspecting local files…":"Fetching and verifying revision…"}</p>}
      {error&&<Alert type="error" message={error}/>}
    </details>
    {!!data.coverage.length&&<>
      <div className="project-tools"><h2>Projects ({data.coverage.length})</h2>
        <Input.Search aria-label="Filter Library" placeholder="Find projects or Nodes" allowClear onChange={e=>setFilter(e.target.value.toLowerCase())}/>
        <Button onClick={()=>choose(nodes.map(n=>n.address))}>Select all</Button>
        <Button onClick={()=>choose([])}>Clear</Button></div>
      {data.coverage.map(c=>{
        const source=data.sources![c.scope];
        const project=nodes.filter(n=>n.scope===c.scope);
        const ids=project.map(n=>n.address);
        const count=ids.filter(id=>selected.includes(id)).length;
        const visible=project.filter(n=>(c.scope+" "+n.label+" "+n.locator).toLowerCase().includes(filter));
        if(filter&&!visible.length)return null;
        return <section key={c.scope} className="workspace">
          <div className="project-line"><div><Checkbox disabled={!ids.length} checked={!!count&&count===ids.length} indeterminate={!!count&&count<ids.length}
            onChange={e=>toggle(ids,e.target.checked)}><strong>{c.scope.split(" · ")[0]}</strong></Checkbox> <span className="format">{source.mode==="YAML"?"Ready":source.mode==="Markdown · read only"?"Read only":source.mode}</span>
          <p className="muted location">{source.location}</p></div>
          <Access scope={c.scope} data={data} update={update}/>
          <Project scope={c.scope} data={data} update={update}/></div>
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

import {Generated} from "./generated";

export function Access({scope,data,update}:{scope:string;data:Response;update:(data:Response)=>void}){
  const [pending,setPending]=useState(false);
  const [error,setError]=useState("");
  const source=data.sources?.[scope];
  if(!source)return null;
  if(source.revision)return <small>Remote snapshot · Read only</small>;
  if(source.mode!=="YAML")return <small>Read only{source.mode==="Markdown · read only"?" · Update this project in Library to edit Rules":""}</small>;
  const enabled=data.editable_scopes?.includes(scope);
  async function toggle(){
    setPending(true);setError("");
    try{update(await request("project",{scope,action:enabled?"read":"edit"}));}
    catch(e){setError(String(e));}
    finally{setPending(false);}
  }
  return <div className="access">
    <strong>{enabled?"✎ Editing":"🔒 Read only"} · {scope.split(" · ")[0]}</strong>
    <Button size="small" loading={pending} onClick={()=>void toggle()}>{enabled?"Switch to read only":"Edit project for this session"}</Button>
    <small>{enabled?"All Nodes in this project save locally.":"Editing allows local writes to all Nodes in this project."}</small>
    {!source.on_demand&&<>
      <small>Enabling editing builds CONTEXT.md and its package. Saving updates them automatically.</small>
      <Generated editing={!!enabled} report={source.outputs} run={async(action,revision)=>{
        setPending(true);setError("");
        try{update(await request("project",{scope,action,revision}));}
        catch(e){setError(String(e));}finally{setPending(false);}
      }}/>
    </>}
    {error&&<Alert type="error" message={error}/>}
  </div>;
}

type Review={revision:string;files?:{path:string;action:string}[];nodes?:string[];warnings?:string[];changes?:string[]};
function UpgradeSummary({review}:{review:Review}){
  const paths=review.nodes??[];
  const notices=new Set(review.warnings);
  const retained=notices.delete("Original source presentation and comments retained in sealed evidence, not all represented as editable typed fields.");
  return <div className="upgrade-summary">
    <strong>{review.files?"Update this folder":"Separate test copy"} · {paths.length} {paths.length===1?"Node":"Nodes"}</strong>
    <ul>{paths.map(path=><li key={path}>{path==="."?"Main project folder":path}</li>)}</ul>
    {review.files&&<>
      <p>Your code stays here. Git history and staged changes stay untouched. ContextCanon saves a private backup before writing.</p>
      <ul className="update-files">{review.files.filter(f=>!f.path.startsWith(".context/durable/")).map(f=><li key={f.path}>{f.action} {f.path}</li>)}</ul>
      <details><summary>Recovery and history files in .context/durable</summary>
        <ul className="update-files">{review.files.filter(f=>f.path.startsWith(".context/durable/")).map(f=><li key={f.path}>{f.action} {f.path}</li>)}</ul>
      </details>
      <p>You can undo this update from Project actions before making further changes. Keep your normal project backup.</p>
    </>}
    {retained&&<p>The original formatting and comments are preserved, but some cannot be edited in the new format.</p>}
    {[...notices].map(warning=><Alert key={warning} type="warning" message={warning}/>)}
  </div>;
}

function Project({scope,data,update}:{scope:string;data:Response;update:(data:Response)=>void}){
  const [name,setName]=useState("");
  const [destination,setDestination]=useState("");
  const [pending,setPending]=useState(false);
  const [error,setError]=useState("");
  const [plan,setPlan]=useState("");
  const [review,setReview]=useState<Review>();
  const [notice,setNotice]=useState("");
  const [operation,setOperation]=useState("");
  const source=data.sources![scope];

  const empty=source.mode==="Empty folder";
  const upgrade=source.mode==="Markdown · read only";
  async function run(action:string,revision?:string){
    setNotice("");setError("");setPending(true);
    try{
      const result=await request("project",{scope,action,name,destination:action==="apply"?destination:"",revision});
      if(action==="onboard")setPlan((result as unknown as {plan:string}).plan);
      else if(!revision&&["review","preview-update","undo-update","cleanup","restore"].includes(action)){
        setReview(result as unknown as Review);setOperation(action);
        if(upgrade&&action==="review")setDestination(previous=>previous||source.location+"-editable");
      }else{
        setReview(undefined);update(result);
        if(action==="update"||action==="undo-update")setNotice(action==="update"
          ?"Project updated here. Enable editing to add Rules. Git has not staged or committed anything."
          :"Original Context files restored.");
      }
    }catch(e){setError(String(e));}
    finally{setPending(false);}
  }
  const testCopy=upgrade&&operation==="review";
  const undo=operation==="undo-update";
  const interrupted=source.mode==="Update interrupted";
  return <details><summary>{source.revision?"Source details":empty?"Create Context":upgrade?"Update project":interrupted?"Restore project":source.mode==="Onboarding required"?"Onboarding":"Project actions"}</summary>
    {notice&&<Alert type="success" message={notice}/>}
    {upgrade&&!source.revision&&!review&&<>
      <p>Keep working in this folder. Update the Context files here so you can add Rules. Preview the file list before anything changes.</p>
      <p>Preparing the preview can take a few minutes.</p>
    </>}
    {pending&&<p role="status"><Spin size="small"/> {upgrade?"Checking the project. This can take several minutes…":"Verifying project…"}</p>}
    {error&&<Alert type="error" message={error}/>}
    <fieldset disabled={pending} className="source-form">

      {source.revision?<p>Cached files remain in your private profile.</p>:source.mode==="Recovery required"?
      <Button onClick={()=>void run("recover")}>Recover interrupted write from this profile</Button>:review?<>{undo?<><p>Restore the original Context files? This removes the update. Later edits will block restoration.</p><ul className="update-files">{review.changes?.map(path=><li key={path}>{path}</li>)}</ul></>:upgrade?<UpgradeSummary review={review}/>:<><p>{operation==="review"?"Create an editable Context in this empty folder?":(operation==="cleanup"?"Remove or reduce the listed generated files? Your Rules stay intact.":"Rebuild the listed generated files from the current checkpoint?")}</p>
        {review.changes&&<ul>{review.changes.map(path=><li key={path}>{path}</li>)}</ul>}
        </>}
        {testCopy&&<>
          <p>For testing only. This copies the whole project, including untracked files, without Git history. The two folders will not sync.</p>
          <label>New folder for the project copy<Input value={destination} onChange={e=>setDestination(e.target.value)}/></label>
          <small>Choose a new folder outside the original project. ContextCanon creates it for you.</small>
          <Alert type="info" message="The test copy gets its own Library entry."
            description="New Rules will be saved only in the project you edit. The original stays selected."/>
        </>}
        <Button type="primary" disabled={testCopy&&!destination.trim()} onClick={()=>void run(operation==="review"?"apply":operation==="preview-update"?"update":operation,review.revision)}>{undo?"Restore original files":testCopy?"Create project copy":upgrade?"Update this folder":"Apply reviewed changes"}</Button>
        <Button onClick={()=>setReview(undefined)}>Cancel</Button>
      </>:interrupted?<Button onClick={()=>void run("undo-update")}>Preview restoration</Button>:empty||upgrade?<>{empty&&<label>Context name<Input placeholder="Context name" value={name} onChange={e=>setName(e.target.value)}/></label>}
        {empty?<Button onClick={()=>void run("review")}>Review creation</Button>:<>
          <Button type="primary" onClick={()=>void run("preview-update")}>Preview update</Button>
          <details><summary>Try on a separate copy instead</summary>
            <p>For testing only. Copies all files including untracked files, without Git history. Changes stay in the copy.</p>
            <Button onClick={()=>void run("review")}>Preview project copy</Button>
          </details>
        </>}</>:
      source.mode==="YAML"?<>
        {source.upgrade_backup&&<Button onClick={()=>void run("undo-update")}>Preview undoing the update</Button>}
        <Button onClick={()=>void run(source.on_demand?"automatic":"manual")}>{source.on_demand?"Generate automatically when editing":"Pause automatic generation"}</Button>
        <p>Changing this preference ends editing. Paused files can become outdated.</p>
        <p>Generated Markdown files let other tools read your Context. Both actions show the file list before you confirm.</p>
        <Popover content="Remove or reduce generated files on disk. ContextCanon can still read your Rules. Other tools may lose access.">
          <Button onClick={()=>void run("cleanup")}>Review removing generated files</Button>
        </Popover>
        <Popover content="Rebuild generated files for other tools from the current checkpoint. This does not undo edits.">
          <Button onClick={()=>void run("restore")}>Review rebuilding generated files</Button>
        </Popover>
      </>:source.mode==="Onboarding required"?<>
        <p>Initialize the reviewed Markdown workflow in this local Git root. This writes onboarding files and Git policy.</p>
        {plan?<p>Continue with Step 01 in {plan}</p>:<Button onClick={()=>void run("onboard")}>Initialize onboarding</Button>}
      </>:<p>Resolve the diagnostic above and refresh.</p>}
      {!interrupted&&!source.runtime&&!review&&<Button type="text" onClick={()=>void run("forget")}>Remove from Library only</Button>}
    </fieldset>
  </details>;
}
