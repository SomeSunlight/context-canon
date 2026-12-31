import {useEffect} from "react";
import {Button} from "antd";

export function EditorHelp({topic=false}:{topic?:boolean}){
  return <p className="editor-help">{topic
    ?"A Topic is a reading list with a trigger. When the condition applies, read the required references. No homework before then."
    :"A Rule tells everyone what to do. If they only need a document in a particular situation, add a Topic for that reading instead."}</p>;
}

export function EditorActions({busy,valid,discard,cancel,resume,close,save,label,paused=false}:{
  busy:boolean;valid:boolean;discard:boolean;cancel:()=>void;resume:()=>void;close:()=>void;save:()=>void;label:string;paused?:boolean;
}){
  useEffect(()=>{
    const key=(e:KeyboardEvent)=>{
      if(paused||busy||e.isComposing)return;
      if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="s"){
        e.preventDefault();if(valid&&!discard)save();
      }
    };
    window.addEventListener("keydown",key);
    return ()=>window.removeEventListener("keydown",key);
  });
  return <div className="editor-actions">{discard?<><strong role="alert">Discard unsaved edits?</strong>
    <Button onClick={resume}>Continue editing</Button><Button danger onClick={close}>Discard draft</Button></>:
    <><Button disabled={busy} onClick={cancel}>Cancel</Button>
      <Button type="primary" loading={busy} disabled={!valid} title="Save (Ctrl+S)" onClick={save}>{label}</Button></>}</div>;
}
