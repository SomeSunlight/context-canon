import {useState} from "react";
import {Alert,Button} from "antd";

export type Outputs={revision?:string;changes?:string[];unknown?:string[];drift?:string[];backup?:string;error?:string;files?:string[]};

function EditorSettings({files}:{files:string[]}){
  const [editor,setEditor]=useState("IntelliJ");
  const safe=files.filter(path=>/^[\w./-]+$/.test(path));
  const snippet=editor==="IntelliJ"
    ?safe.map(path=>"!file:"+path).join("&&")
    :JSON.stringify({"search.exclude":Object.fromEntries(safe.map(path=>[path,true]))},null,2);
  return <details><summary>Exclude generated files from search</summary>
    <label>Editor <select value={editor} onChange={e=>setEditor(e.target.value)}>
      <option>IntelliJ</option><option>VS Code</option></select></label>
    <p>{editor==="IntelliJ"?"Create a custom Scope and select it in Find or Replace.":"Merge these entries into workspace settings and enable search exclusions."} Use the project root. Refresh after file changes.</p>
    {safe.length!==files.length&&<p>Paths with spaces or special characters need manual configuration.</p>}
    <textarea aria-label="Search settings" readOnly rows={4} style={{width:"100%"}} value={snippet} onFocus={e=>e.target.select()}/>
  </details>;
}

export function Generated({report,editing,run}:{report?:Outputs;editing:boolean;run:(action:string,revision?:string)=>void}){
  const paths=report?.changes??[];
  function download(){
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([paths.join("\n")+"\n"],{type:"text/plain"}));
    a.download="contextcanon-changes.txt";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  }
  return <div>
    <Button size="small" onClick={()=>run("files")}>Check generated files</Button>
    {report?.error&&<Alert type="error" message={report.error}/>}
    {report?.backup&&<p>External changes backed up in {report.backup}</p>}
    {report?.revision&&!paths.length&&<small> Generated files matched at last check.</small>}
    {!!paths.length&&<Alert type="warning" message={paths.length+" generated files need attention"} description={<>
      <p>ContextCanon maintains these outputs from your saved project. Edits here will be replaced. Project saves pause until resolved.</p>
      <ul>{paths.map(path=><li key={path}>{path} · {report?.unknown?.includes(path)?"ownership unknown":report?.drift?.includes(path)?"changed outside ContextCanon":"pending"}</li>)}</ul>
      <Button onClick={download}>Export list</Button>
      {report?.unknown?.length?<p>Preserve unrecognized files elsewhere and check again. ContextCanon cannot replace them.</p>:
        editing?<Button onClick={()=>run("reset-files",report?.revision)}>Back up changes and regenerate listed files</Button>:<p>Enable editing to repair files.</p>}
    </>}/>}
    {!!report?.files?.length&&<EditorSettings files={report.files}/>}
  </div>;
}
