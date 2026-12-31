import {useEffect,useState} from "react";
import {Alert,Button,Input,Modal,Select,Spin} from "antd";
import {request} from "./api";
import type {Query} from "./api";

type Listing={root:string;parent:string;separator:string;items:string[]};
export function FolderChooser({choose,close}:{choose:(path:string)=>void;close:()=>void}){
  const [data,setData]=useState<Listing>();
  const [filter,setFilter]=useState("");
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  async function load(location:string){
    setBusy(true);setError("");
    try{setData(await request("folders",{location}) as unknown as Listing);setFilter("");}
    catch(e){setError(String(e));}finally{setBusy(false);}
  }
  useEffect(()=>{void load("");},[]);
  return <Modal open title="Choose a local folder" onCancel={close} okText="Use this folder"
    okButtonProps={{disabled:!data||busy}} onOk={()=>data&&choose(data.root)}>
    {error&&<Alert type="warning" message={error}/>}
    {data&&<><Button disabled={busy} onClick={()=>void load(data.parent)}>↑ Parent folder</Button>
      <p className="address">{data.root}</p>
      <Input placeholder="Filter folders" allowClear value={filter} onChange={e=>setFilter(e.target.value)}/>
      <div className="folder-results">{data.items.filter(n=>n.toLowerCase().includes(filter.toLowerCase())).map(n=>
        <Button type="text" disabled={busy} key={n} onClick={()=>void load(data.root+(data.root.endsWith(data.separator)?"":data.separator)+n)}>📁 {n}</Button>)}</div></>}
    {busy&&<Spin/>}
  </Modal>;
}

export function ReferenceChooser({owner,spec,contexts,choose,close,personal}:{owner:string;spec:Query;contexts:boolean;choose:(paths:string[])=>void;close:()=>void;personal:boolean}){
  const [items,setItems]=useState<string[]>([]);
  const [values,setValues]=useState<string[]>([]);
  const [file,setFile]=useState<File>();
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const body={address:owner,loaded:spec.loaded,observation:spec.observation,contexts};
  useEffect(()=>{
    request("reference-choices",body).then(r=>setItems((r as unknown as Listing).items)).catch(e=>setError(String(e)));
  },[]);
  async function add(){
    if(!file){choose(values);return;}
    setBusy(true);
    try{
      if(file.size>8388608)throw Error("Choose a file up to 8 MiB.");
      const reader=new FileReader();
      const document=await new Promise<string>((resolve,reject)=>{
        reader.onload=()=>resolve(String(reader.result).split(",")[1]);
        reader.onerror=()=>reject(Error("File unavailable"));reader.readAsDataURL(file);
      });
      const result=await request("reference-choices",{...body,name:file.name,document}) as unknown as Listing;
      choose([...values,...result.items]);
    }catch(e){setError(String(e));}finally{setBusy(false);}
  }
  return <Modal open title={contexts?"Choose Contexts":"Choose files"} onCancel={close} onOk={()=>void add()}
    okText={file?"Copy file and add":"Add references"} confirmLoading={busy} closable={!busy} maskClosable={false}
    keyboard={!busy} cancelButtonProps={{disabled:busy}} okButtonProps={{disabled:!file&&!values.length}}>
    <Select mode="multiple" showSearch style={{width:"100%"}} placeholder="Search by name or path" value={values} onChange={setValues}
      options={items.map(value=>({value,label:value}))}/>
    {personal&&!contexts&&<details><summary>Copy a document from elsewhere</summary>
      <p>A separate copy goes into reference-files in this Node immediately. Cancelling the draft leaves the copy in place. Changes to the original do not sync.</p>
      <input type="file" disabled={busy} accept=".md,.txt,.csv,.pdf,.png,.jpg,.jpeg,.docx,.xlsx" onChange={e=>setFile(e.target.files?.[0])}/>
    </details>}
    {error&&<Alert type="error" message={error}/>}
  </Modal>;
}
