import {useState} from "react";
import {Alert,Button,Modal} from "antd";

export type Outputs={first?:boolean;revision?:string;changes?:string[];unknown?:string[];drift?:string[];backup?:string;error?:string;files?:string[]};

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
  const [review,setReview]=useState(false);
  const alarm=!!report?.drift?.length;
  const unknown=!!report?.unknown?.length;
  const title=alarm?"Generated files changed outside ContextCanon":
    unknown?(report?.first?"First comparison with existing files":"Unrecognized files at output paths"):"Update generated files";
  return <div className="generated">
    {paths.length>0&&<Button danger={alarm} type="primary" onClick={()=>setReview(true)}>
      {alarm?"Review external changes":unknown?"Review existing files":"Review updates"} ({paths.length})
    </Button>}
    <Button size="small" onClick={()=>run("files")}>Check generated files</Button>
    {report?.error&&<Alert type="error" message={report.error}/>}
    {report?.backup&&<p>Previous files backed up in {report.backup}</p>}
    {report?.revision&&!paths.length&&<small>Generated files matched at last check.</small>}
    <Modal open={review&&paths.length>0} title={title} width={660} onCancel={()=>setReview(false)}
      footer={<div className="file-actions">
        <Button onClick={download}>Export list</Button>
        <Button onClick={()=>setReview(false)}>Close</Button>
        {editing&&<Button type="primary" danger={alarm} onClick={()=>{
          setReview(false);run(unknown?"adopt-files":"reset-files",report?.revision);
        }}>Back up changes and regenerate listed files</Button>}
      </div>}>
      {alarm&&<Alert type="error" message="Files differ from the last verified output. Check your Git diff before resetting them."/>}
      {unknown&&<p>These files may come from an earlier version. We have no saved comparison for them, so we cannot tell whether anyone edited them.</p>}
      <p>Project saves are paused. Review the paths below. Regenerating backs up unverified and externally changed files in your private profile, then replaces the listed outputs from your saved project.</p>
      <ul className="output-paths">{paths.map(path=><li key={path}>{path} · {report?.unknown?.includes(path)?"no previous comparison":report?.drift?.includes(path)?"external change":"update"}</li>)}</ul>
      {!editing&&<p>Enable editing to regenerate files.</p>}
    </Modal>
    {!!report?.files?.length&&<EditorSettings files={report.files}/>}
  </div>;
}
