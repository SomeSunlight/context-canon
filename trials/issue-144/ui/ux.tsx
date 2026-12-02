import React, {useEffect, useState} from "react";
import {createRoot} from "react-dom/client";
import {Alert, Button, ConfigProvider, Divider, Empty, Form, Input, Modal, Segmented, Select, Space, Splitter, Tooltip, Tree, Typography, theme} from "antd";
import type {TreeDataNode} from "antd";
import {fixture} from "./ux-fixture";
import "./ux.css";

const {Title, Text, Paragraph} = Typography;
type Rule = typeof fixture.rules[number];
type Relation = typeof fixture.edges[number];
type Dependency = typeof fixture.dependencies[number];
type Perspective = "Parents" | "Dependencies" | "Changes";
type Item = {kind:"node"|"rule"|"file"|"edge"|"dependency"|"change"|"boundary"|"group"; id:string; edge?:Relation; dep?:Dependency; text?:string};
type Dialog = {kind:"rule"; node:string; rule?:Rule} | {kind:"edge"; relation:Relation; old?:Relation} | {kind:"dependency"; relation:Dependency; old?:Dependency};

const changes = [
  {id:"observed",title:"Observed changes",text:"Illustrative findings against a known baseline. They are not findings about the live Dispatcher installation."},
  {id:"privacy",title:"Proxy telemetry privacy",text:"Example change: a requirement about not duplicating prompt content changes. Dispatcher Code must assess applicability and implementation against the new revision."},
  {id:"privacy-code",title:"Dispatcher Code · rule assessment",text:"New revision available; acceptance pending. Implementation evidence for the new revision is unknown."},
  {id:"privacy-doc",title:"README.md · potential impact",text:"Review whether the documented telemetry contract still reflects the intended behavior. A dependency is not proof of a defect."},
  {id:"privacy-action",title:"Review telemetry and update documentation",text:"One shared action may address both findings; each finding retains its own closure obligation."},
  {id:"future",title:"Planned changes",text:"An intent is authored at its origin before a source delta exists. It is not yet a completed action."},
  {id:"strata",title:"Extend native Strata telemetry",text:"Illustrative future intent: capture native engine metrics. This example does not assert the actual status of the S05 issue."},
  {id:"strata-code",title:"Dispatcher Code · local concretization",text:"Assess the native API and map valid metrics to engine-neutral data."},
  {id:"strata-doc",title:"Documentation · local concretization",text:"Document metric meaning and unavailable fields."},
  {id:"grouped",title:"Grouped work",text:"A grouping of related findings and planned actions. No independent duplicate source of truth."},
  {id:"package",title:"Telemetry review package",text:"Related privacy findings and future telemetry work can be coordinated. Overlap must not erase separate obligations or imply automatic approval."},
];
const nodeById = (id:string) => fixture.nodes.find(n=>n.id===id);
const fileName = (p:string) => p.split("/").at(-1) ?? p;
const nodeLabel = (id:string) => nodeById(id)?.title ?? id;
const initialSelection = "n:dw/gh/ld";
const classes = ["Binding requirement","Recommendation","Information"];

function stateText(rule:Rule) {
  const delivery = !rule.available ? "Unavailable" : rule.accepted ? "Accepted revision" : "Update available · acceptance pending";
  const verification = rule.cls!=="Binding requirement" ? "No strict verification in this example" : rule.implementation==="verified" ? "Evidence recorded (example)" : "Implementation unknown";
  return {delivery,verification,pending:!rule.accepted||!rule.available};
}

function Workspace() {
  const [perspective,setPerspective] = useState<Perspective>("Parents");
  const [rules,setRules] = useState<Rule[]>(fixture.rules);
  const [edges,setEdges] = useState<Relation[]>(fixture.edges);
  const [deps,setDeps] = useState<Dependency[]>(fixture.dependencies);
  const [selected,setSelected] = useState<string[]>([initialSelection]);
  const [dialog,setDialog] = useState<Dialog|null>(null);
  const [info,setInfo] = useState(false);
  const [note,setNote] = useState("");
  const [boundary,setBoundary] = useState(false);
  const [form] = Form.useForm();
  const [height,setHeight] = useState(window.innerHeight);
  const {token} = theme.useToken();
  useEffect(()=>{const fn=()=>setHeight(window.innerHeight); window.addEventListener("resize",fn); return ()=>window.removeEventListener("resize",fn);},[]);
  const items = new Map<string,Item>();
  function treeItem(key:string,title:React.ReactNode,item:Item,children?:TreeDataNode[]):TreeDataNode {
    items.set(key,item);
    return {key,title,children,isLeaf:!children?.length};
  }
  function muted(text:string){return <Text type="secondary" className="ux-meta">{text}</Text>}
  function ruleItem(r:Rule,path:string) {
    return treeItem("r:"+path+"/"+r.id,<span>{muted("#"+r.num)} {r.title}{stateText(r).pending&&<Text type="warning"> · update</Text>}</span>,{kind:"rule",id:r.id});
  }
  function fileItem(file:string,path:string,ancestry:string[]=[]):TreeDataNode {
    const children=ancestry.length<7&&!ancestry.includes(file)
      ? deps.filter(d=>d.provider===file).map(d=>{
          const child=fileItem(d.consumer,path+"/"+file+"/"+d.kind,[...ancestry,file]);
          const key=String(child.key);
          items.set(key,{kind:"dependency",id:d.consumer,dep:d});
          return {...child,title:<span>{fileName(d.consumer)} {muted(d.status==="observed"?"import":"proposed")}</span>};
        }):[];
    return treeItem("f:"+path+"/"+file,<span title={file}>{fileName(file)} {ancestry.includes(file)&&muted("cycle")}</span>,{kind:"file",id:file},children);
  }
  function nodeTree(id:string,path:string,ancestors:string[],incoming?:Relation):TreeDataNode {
    const n=nodeById(id)!;
    const repeated=ancestors.includes(id);
    const children:TreeDataNode[]=[];
    if(!repeated && ancestors.length<12) {
      for(const e of edges.filter(e=>e.provider===id)) children.push(nodeTree(e.consumer,path+"/"+e.consumer+ (e.kind==="Reference"?"~ref":""),[...ancestors,id],e));
      const local=rules.filter(r=>r.node===id);
      if(local.length)children.push(treeItem("g:"+path+"/rules",<span>Rules {muted(String(local.length))}</span>,{kind:"group",id:id,text:"rules"},local.map(r=>ruleItem(r,path))));
      if(n.files.length)children.push(treeItem("g:"+path+"/files",<span>Files {muted(String(n.files.length))}</span>,{kind:"group",id:id,text:"files"},n.files.map(f=>fileItem(f,path))));
    }
    const label=<span>{n.title} {muted(n.alias)}{id==="candidate"&&muted(" · unbound candidate")}{incoming?.status==="proposed"&&<Text type="warning"> · proposed</Text>}{incoming?.kind==="Reference"&&muted("ref")}{repeated&&muted("cycle")}</span>;
    return treeItem("n:"+path,label,{kind:"node",id,edge:incoming},children);
  }
  function changeItem(id:string,children?:TreeDataNode[],occurrence="") {
    const c=changes.find(c=>c.id===id)!;
    return treeItem("c:"+occurrence+id,c.title,{kind:"change",id,text:c.text},children);
  }
  let tree:TreeDataNode[];
  let expanded:string[];
  if(perspective==="Parents"){
    const roots=fixture.nodes.filter(n=>!edges.some(e=>e.consumer===n.id));
    tree=roots.map(n=>nodeTree(n.id,n.id,[]));
    tree.unshift(treeItem("boundary:upstream",<span>… {muted("Discover upstream")}</span>,{kind:"boundary",id:"upstream"}));
    tree.push(treeItem("boundary:downstream",<span>… {muted("Discover downstream")}</span>,{kind:"boundary",id:"downstream"}));
    expanded=["n:dw","n:dw/gh","n:dw/gh/ld"];
  }else if(perspective==="Dependencies"){
    tree=fixture.nodes.filter(n=>n.files.length).map(n=>treeItem("d:"+n.id,<span>{n.title} {muted(n.alias)}</span>,{kind:"node",id:n.id},n.files.map(f=>fileItem(f,n.id))));
    expanded=["d:ld","d:code","d:defaults","f:code/src/dispatcher_core.py"];
  }else{
    tree=[changeItem("observed",[changeItem("privacy",[changeItem("privacy-code"),changeItem("privacy-doc"),changeItem("privacy-action")])]),changeItem("future",[changeItem("strata",[changeItem("strata-code"),changeItem("strata-doc")])]),changeItem("grouped",[changeItem("package",[changeItem("privacy-action",undefined,"package/"),changeItem("strata-code",undefined,"package/"),changeItem("strata-doc",undefined,"package/")])])];
    expanded=["c:observed","c:privacy","c:future","c:strata","c:grouped","c:package"];
  }
  const selection=selected.map(k=>items.get(k)).filter((x):x is Item=>!!x);
  const active=selection.length?selection: [{kind:"node",id:"ld"} as Item];
  function switchPerspective(p:Perspective) {
    setPerspective(p);setSelected(p==="Parents"?[initialSelection]:p==="Dependencies"?["d:ld"]:["c:observed"]);setNote("");
  }
  function openDialog(d:Dialog) {
    form.resetFields();
    setDialog(d);
    if(d.kind==="rule") form.setFieldsValue(d.rule?{title:d.rule.title,text:d.rule.text,why:d.rule.why,cls:d.rule.cls}:{title:"",text:"",why:"",cls:"Binding requirement"});
    else form.setFieldsValue(d.kind==="edge"?{kind:d.relation.kind,binding:d.relation.binding}:{kind:d.relation.kind});
  }
  function cyclic(provider:string,consumer:string,old?:Relation){
    const visited=new Set<string>(),todo=[consumer];
    while(todo.length){const x=todo.pop()!;if(x===provider)return true;if(visited.has(x))continue;visited.add(x);todo.push(...edges.filter(e=>e!==old&&e.provider===x).map(e=>e.consumer));}
    return false;
  }
  async function save(){
    if(!dialog)return;
    const values=await form.validateFields();
    if(dialog.kind==="rule"){
      if(dialog.rule){
        setRules(prev=>prev.map(r=>r.id===dialog.rule!.id?{...r,title:values.title,text:values.text,why:values.why||"",cls:values.cls,implementation:"unknown"}:r));
      }else{
        const num=Math.max(0,...rules.filter(r=>r.node===dialog.node).map(r=>r.num))+1;
        setRules(prev=>[...prev,{id:crypto.randomUUID(),node:dialog.node,num,title:values.title,text:values.text,why:values.why||"",cls:values.cls,available:true,accepted:true,implementation:"unknown"}]);
      }
    }else if(dialog.kind==="edge"){
      const e={...dialog.relation,kind:values.kind,binding:values.binding,status:"proposed"};
      if(cyclic(e.provider,e.consumer,dialog.old)){setNote("This proposed link would create a cycle in the sketch.");setDialog(null);return;}
      if(edges.some(x=>x!==dialog.old&&x.provider===e.provider&&x.consumer===e.consumer&&x.kind===e.kind)){setNote("That relationship is already shown.");setDialog(null);return;}
      setEdges(prev=>[...prev.filter(x=>x!==dialog.old),e]);
    }else{
      const d={...dialog.relation,kind:values.kind,status:"proposed"};
      if(deps.some(x=>x!==dialog.old&&x.provider===d.provider&&x.consumer===d.consumer&&x.kind===d.kind)){setNote("That dependency is already shown.");setDialog(null);return;}
      setDeps(prev=>[...prev.filter(x=>x!==dialog.old),d]);
    }
    setDialog(null);setNote("Sketch updated for this session. No project files or contracts changed.");
  }
  function drop(from:string,to:string){
    const a=items.get(from),b=items.get(to);
    if(!a||!b||a.id===b.id)return;
    if(perspective==="Parents"&&a.kind==="node"&&b.kind==="node")openDialog({kind:"edge",relation:{provider:a.id,consumer:b.id,kind:"Parent",binding:nodeById(a.id)?.revision??"unknown",status:"proposed"}});
    if(perspective==="Dependencies"&&["file","dependency"].includes(a.kind)&&["file","dependency"].includes(b.kind))openDialog({kind:"dependency",relation:{provider:a.id,consumer:b.id,kind:"Depends on",status:"proposed"}});
  }
  function inspect(item:Item){
    if(item.edge)openDialog({kind:"edge",relation:item.edge,old:item.edge});
    else if(item.dep)openDialog({kind:"dependency",relation:item.dep,old:item.dep});
    else if(item.kind==="boundary"){setBoundary(true);setNote("Discovery simulated: no live remote lookup was performed. Known accepted contracts remain unchanged.");}
  }
  function renderRule(r:Rule,showOrigin=false){
    const st=stateText(r),origin=nodeById(r.node);
    return <section className="ux-rule" key={r.id}>
      <div className="ux-line">
        <Title level={5} className="ux-rule-title">{muted((showOrigin?origin?.alias??"":"")+"#"+r.num)} {r.title}</Title>
        <Tooltip title={origin?.external?"Accepted external material is read-only in this sketch":"Edit rule"}><Button type="text" size="small" aria-label={"Edit "+r.title} disabled={origin?.external} onClick={()=>openDialog({kind:"rule",node:r.node,rule:r})}>✎</Button></Tooltip>
      </div>
      <Paragraph className="ux-content">{r.text}</Paragraph>
      {r.why&&<Paragraph type="secondary" className="ux-why">{r.why}</Paragraph>}
      <Space size={9} wrap>
        <Text type="secondary" className="ux-meta">{r.cls}</Text>
        <Tooltip title="Delivery and acceptance are independent of implementation"><Text type={st.pending?"warning":"secondary"} className="ux-meta">{st.delivery}</Text></Tooltip>
        <Text type="secondary" className="ux-meta">{st.verification}</Text>
        {info&&muted("Example state · "+r.id)}
      </Space>
    </section>;
  }
  function inherited(id:string){
    const seen=new Set<string>(),todo=edges.filter(e=>e.consumer===id&&e.kind==="Parent"&&e.status==="accepted").map(e=>e.provider);
    while(todo.length){const p=todo.shift()!;if(seen.has(p))continue;seen.add(p);todo.push(...edges.filter(e=>e.consumer===p&&e.kind==="Parent"&&e.status==="accepted").map(e=>e.provider));}
    return [...seen].reverse();
  }
  function nodeDocument(id:string,group?:string){
    const n=nodeById(id);if(!n)return null;
    const own=rules.filter(r=>r.node===id),pending=own.filter(r=>stateText(r).pending);
    return <div key={id}>
      <div className="ux-line"><Title level={2}>{n.title} {muted(n.alias)}</Title>{!n.external&&<Tooltip title="Create rule"><Button size="small" type="text" aria-label="Add rule" onClick={()=>openDialog({kind:"rule",node:id})}>+ Rule</Button></Tooltip>}</div>
      <Text type="secondary" className="ux-meta">{n.path} · {n.revision}</Text>
      {id==="candidate"&&<Alert type="info" showIcon message="Illustrative import candidate; no accepted connection."/>}
      {!group&&n.overview.length>0&&<><Title level={4}>Overview</Title>{n.overview.map((s,i)=><Paragraph key={i}>{s}</Paragraph>)}</>}
      {group!=="files"&&<>
        {pending.length>0&&<><Title level={4}>Needs attention</Title>{pending.map(r=><Paragraph key={r.id}><Text type="warning">●</Text> {r.title} — update available (example)</Paragraph>)}</>}
        <Title level={4}>Local rules</Title>{own.length?own.map(r=>renderRule(r)):muted("No local rules")}
        {inherited(id).map(parent=>{const rr=rules.filter(r=>r.node===parent);return rr.length>0&&<section key={parent}><Divider/><Title level={4}>Rules from {nodeLabel(parent)}</Title>{rr.map(r=>renderRule(r,true))}</section>;})}
      </>}
      {group!=="rules"&&n.files.length>0&&<><Divider/><Title level={4}>Files</Title>{n.files.map(f=><Paragraph key={f} className="ux-file">{f}</Paragraph>)}</>}
      {!group&&<><Divider/><Title level={4}>Relationships</Title>{edges.filter(e=>e.consumer===id||e.provider===id).map((e,i)=><div className="ux-line" key={i}><Text>{nodeLabel(e.provider)} → {nodeLabel(e.consumer)} {muted(e.kind+" · "+e.status)}</Text><Tooltip title="Inspect relationship"><Button type="text" size="small" aria-label="Inspect relationship" onClick={()=>openDialog({kind:"edge",relation:e,old:e})}>⋯</Button></Tooltip></div>)}</>}
    </div>;
  }
  function document(item:Item){
    if(item.kind==="rule"){const r=rules.find(r=>r.id===item.id);return r&&<div key={r.id}><Text type="secondary">{nodeLabel(r.node)} / Rule</Text>{renderRule(r,true)}</div>;}
    if(item.kind==="node"||item.kind==="group")return nodeDocument(item.id,item.text);
    if(item.kind==="file"||item.kind==="dependency")return <section key={item.id}><Title level={2}>{fileName(item.id)}</Title><Paragraph type="secondary">{item.id}</Paragraph><Title level={4}>Known dependencies</Title>{deps.filter(d=>d.provider===item.id||d.consumer===item.id).map((d,i)=><div key={i} className="ux-line"><Text>{d.provider} → {d.consumer} {muted(d.kind+" · "+d.status)}</Text><Button size="small" type="text" onClick={()=>openDialog({kind:"dependency",relation:d,old:d})}>⋯</Button></div>)}<Paragraph type="secondary">Observed Python imports are from source; document relationships are illustrative proposals.</Paragraph></section>;
    if(item.kind==="change")return <section key={item.id}><Title level={2}>{changes.find(c=>c.id===item.id)?.title}</Title><Paragraph>{item.text}</Paragraph><Text type="secondary">Illustrative change-management view — no real change status asserted.</Text></section>;
    return <section key={item.id}><Title level={2}>Discover more</Title><Paragraph>Known workspace coverage ends here. In the future this can discover authorized live candidates or retrieve accepted contract material, without replacing accepted bindings.</Paragraph><Button onClick={()=>inspect(item)}>Explore (simulation)</Button>{boundary&&<Paragraph type="secondary">No additional nodes are available in this fixture.</Paragraph>}</section>;
  }
  return <div className="ux-shell" style={{background:token.colorBgContainer,color:token.colorText}}>
    <header className="ux-header" style={{borderColor:token.colorBorderSecondary}}>
      <Space size={12}><Text strong>ContextCanon</Text><Text type="secondary">Workspace</Text><Text strong>Llama Dispatcher</Text><Text type="secondary" className="ux-meta">UX sketch · simulated states</Text></Space>
      <Space><Tooltip title="Show interaction hints and technical detail"><Button type="text" size="small" onClick={()=>setInfo(!info)} aria-label="Information">ⓘ</Button></Tooltip><Tooltip title="Reset the sketch"><Button type="text" size="small" onClick={()=>location.reload()} aria-label="Reset">↻</Button></Tooltip></Space>
    </header>
    <Splitter style={{height:"calc(100dvh - 49px)"}}>
      <Splitter.Panel defaultSize="34%" min={270} max="65%">
        <div className="ux-nav">
          <Segmented<Perspective> block options={["Parents","Dependencies","Changes"]} value={perspective} onChange={switchPerspective}/>
          {info&&<Paragraph type="secondary" className="ux-hint">Select to read · Ctrl+click for multiple · double-click a linked node to inspect the relationship · drag provider onto consumer to propose a connection. No real writes.</Paragraph>}
          <Tree key={perspective} treeData={tree} multiple blockNode showLine virtual height={Math.max(180,height-(info?200:105))}
            defaultExpandedKeys={expanded} selectedKeys={selected}
            onSelect={keys=>setSelected(keys.map(String))}
            draggable={{icon:false,nodeDraggable:n=>{const i=items.get(String(n.key));return perspective==="Parents"?i?.kind==="node":perspective==="Dependencies"?["file","dependency"].includes(i?.kind??""):false;}}}
            allowDrop={({dropNode,dropPosition})=>{const i=items.get(String(dropNode.key));return dropPosition===0&&(perspective==="Parents"?i?.kind==="node":perspective==="Dependencies"?["file","dependency"].includes(i?.kind??""):false);}}
            onDrop={e=>{if(!e.dropToGap)drop(String(e.dragNode.key),String(e.node.key));}}
            onDoubleClick={(_,n)=>{const item=items.get(String(n.key));if(item)inspect(item);}}/>
        </div>
      </Splitter.Panel>
      <Splitter.Panel>
        <article className="ux-doc">
          {note&&<Alert message={note} type="info" closable onClose={()=>setNote("")}/>}
          {info&&<Paragraph type="secondary">Source-derived fixture at {fixture.source.slice(0,7)}. Short addresses, candidate, classes, status and change examples are illustrative. All edits are in-memory; reload resets.</Paragraph>}
          {active.map((item,i)=><React.Fragment key={item.kind+item.id+i}>{i>0&&<Divider/>}{document(item)}</React.Fragment>)}
        </article>
      </Splitter.Panel>
    </Splitter>
    <Modal open={dialog!==null} forceRender title={dialog?.kind==="rule"?(dialog.rule?"Edit rule":"New rule"):dialog?.kind==="edge"?"Relationship":"File dependency"} onCancel={()=>setDialog(null)} onOk={()=>{void save().catch(()=>{});}} okText="Apply to sketch">
      <Form form={form} layout="vertical" preserve={false} autoComplete="off">
        {dialog?.kind==="rule"?<>
          <Form.Item name="title" label="Title" rules={[{required:true}]}><Input autoFocus/></Form.Item>
          <Form.Item name="text" label="Rule" rules={[{required:true}]}><Input.TextArea autoSize={{minRows:3,maxRows:8}}/></Form.Item>
          <Form.Item name="cls" label="Producer intent (candidate classes)" rules={[{required:true}]}><Select options={classes.map(x=>({label:x,value:x}))}/></Form.Item>
          <Form.Item name="why" label="Why (optional)"><Input.TextArea autoSize/></Form.Item>
          <Text type="secondary">Delivery, acceptance and implementation state are derived from separate example facts, not an editable compliance field.</Text>
        </>:dialog?.kind==="edge"?<>
          <Paragraph>{nodeLabel(dialog.relation.provider)} → {nodeLabel(dialog.relation.consumer)}</Paragraph>
          <Form.Item name="kind" label="Kind" rules={[{required:true}]}><Select options={["Parent","Reference"].map(x=>({label:x,value:x}))}/></Form.Item>
          <Form.Item name="binding" label="Candidate revision"><Input/></Form.Item>
          <Text type="secondary">This creates a proposal only, not a real acceptance or a filesystem move.</Text>
        </>:dialog?.kind==="dependency"?<>
          <Paragraph>{dialog.relation.provider} → {dialog.relation.consumer}</Paragraph>
          <Form.Item name="kind" label="Relationship type" rules={[{required:true}]}><Select options={["Depends on","Python import","Documents behavior","Documents configuration","Documents schema","Implements","Verifies"].map(x=>({label:x,value:x}))}/></Form.Item>
        </>:null}
      </Form>
    </Modal>
  </div>;
}

function App(){
  const media=window.matchMedia("(prefers-color-scheme: dark)");
  const [dark,setDark]=useState(media.matches);
  useEffect(()=>{const listener=(e:MediaQueryListEvent)=>setDark(e.matches);media.addEventListener("change",listener);return()=>media.removeEventListener("change",listener);},[]);
  return <ConfigProvider theme={{algorithm:dark?theme.darkAlgorithm:theme.defaultAlgorithm,token:{fontSize:14},components:{Tree:{titleHeight:25}}}}><Workspace/></ConfigProvider>;
}
createRoot(document.getElementById("root")!).render(<App/>);
