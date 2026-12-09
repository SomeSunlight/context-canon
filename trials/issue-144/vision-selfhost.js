// Self-hosting view adapter; uses the same graph and read-only source evidence.
const selfKey=p=>"library:"+p.manifest.node.id+"@"+p.manifest.node.version;
const SELF_GATE=selfKey(SELFHOST.packs[0]), SELF_FW=selfKey(SELFHOST.packs[1]);
const selfIssue=n=>"selfhost:issue:"+n;
const selfDoc=p=>"selfhost:document:"+p;
const selfURL=(ref,path)=>"https://github.com/SomeSunlight/context-canon/blob/"+ref+"/"+path;
const selfAreas=[
 {id:"api",title:"Application API & CLI / MCP",note:"Candidate boundary: shared operations and authorization. Start as a design area; no independent normative rules approved.",issues:[151,155]},
 {id:"compiler",title:"Graph, revisions & compilation",note:"Existing Compiler implementation and Composition Topics already govern this scope. Reuse them; split a Context only if independently meaningful governance emerges.",issues:[144,153]},
 {id:"workspace",title:"Workspace & discovery",note:"Personal configuration and discovery, not normative project membership. GUI plus API design area.",issues:[154,153]},
 {id:"guidance",title:"Process Guidance",note:"Shared descriptive catalog, not an executable workflow. Initially a cross-cutting design area.",issues:[155]},
 {id:"sources",title:"Sources & interpretations",note:"Immutable originals and independent interpretations. Candidate separate boundary only when its own authority and rules are justified.",issues:[143,152]},
 {id:"work",title:"Work, change & learning",note:"One Issue authority; plans, decisions and learning link to it. Reuse Development Workflow rather than copying rules.",issues:[151,152,153]}
];
function installSelfhost(){
 const byCanonical=new Map(SELFHOST.packs.map(p=>[p.manifest.node.id,selfKey(p)]));
 for(const p of SELFHOST.packs){
  const id=selfKey(p),m=p.manifest,ctx=objects.get(id);
  if(!ctx)throw Error("Missing self-host context "+id);
  ctx.selfhost=true;ctx.package=m;
  for(const rule of m.rules.filter(x=>x.origin_node_id===m.node.id)){
   const rid=id+"/rule/"+rule.id,o=objects.get(rid);
   if(!o)throw Error("Missing local rule "+rid);
   o.rule=rule;
  }
  for(const t of m.topics.filter(x=>x.origin_node_id===m.node.id)){
   const tid=id+"/topic/"+t.id;
   put(tid,"Topic",t.title,"knowledge",{owner:id,selfhost:true,library:true,alias:t.id,topic:t});own(id,tid);
   for(const x of t.targets){
    if(x.kind==="context-node"){const to=byCanonical.get(x.target_node_id);if(to)edge(tid,to,"Topic reading target",{provenance:"Actual accepted package manifest; not normative inheritance."});continue}
    const rid=id+"/resource/"+x.resource_id;
    if(!objects.has(rid)){const f=m.files.find(f=>f.path===x.locator);put(rid,"Resource",x.locator.split("/").at(-1),"knowledge",{owner:id,selfhost:true,library:true,alias:x.resource_id,resource:{path:(p.root?p.root+"/":"")+x.locator,sha:f?.sha256||null,ref:SELFHOST.accepted}});own(id,rid)}
    edge(tid,rid,"Topic reading target",{provenance:x.intent});
   }
  }
 }
 for(const p of SELFHOST.packs)for(const x of p.manifest.sources){const from=byCanonical.get(x.id),to=selfKey(p);if(from&&x.relationship==="parent")edge(from,to,"Parent",{library:true,binding:x,provenance:"Exact accepted source version and both manifest digests cross-checked against frozen parent manifest."})}
 edge(SELF_FW,GUI_DRAFT,"Candidate Parent (not active)",{sim:true,provenance:"Candidate only; not imported or active."});
 for(const d of SELFHOST.docs){const id=selfDoc(d.path);put(id,"Projection",d.path.split("/").at(-1).replace(/\.md$/,""),"work",{owner:SELF_FW,selfhost:true,library:true,record:d});own(SELF_FW,id)}
 for(const i of SELFHOST.issues){const owner=i.number===154?GUI_DRAFT:SELF_FW,id=selfIssue(i.number);put(id,"Task","#"+i.number+" · "+i.title,"tasks",{owner,selfhost:true,library:true,realIssue:i,goal:i.title});own(owner,id)}
 for(const n of [143,151,152,153,154,155,156])edge(selfIssue(144),selfIssue(n),"Design grouping (proposed)",{sim:true,provenance:"Preview organization, not a GitHub sub-issue relation."});
 edge(selfIssue(149),selfIssue(156),"Design grouping (proposed)",{sim:true});
 for(const [a,b] of [[153,154],[151,155],[143,152]])edge(selfIssue(a),selfIssue(b),"Design coordination (proposed)",{sim:true,provenance:"Review suggestion; not a verified blocking dependency."});
 for(const a of selfAreas){const id="selfhost:area:"+a.id;put(id,"Work",a.title,"work",{owner:SELF_FW,selfhost:true,library:true,area:a,sim:true});own(SELF_FW,id);for(const n of a.issues)edge(id,selfIssue(n),"Design relevance (proposed)",{sim:true})}
 const decision="selfhost:decision:phase1";put(decision,"Decision","Complete owner review; explore self-hosting","decisions",{owner:SELF_FW,selfhost:true,library:true,realDecision:SELFHOST.review});own(SELF_FW,decision);edge(decision,selfIssue(156),"Owner direction");
 edge(selfIssue(156),selfDoc("PLAN.md"),"Planning evidence");edge(selfIssue(156),selfDoc("STATE.md"),"State evidence");edge(selfIssue(144),selfDoc("plans/issue-144-architecture-overview.md"),"Design evidence");edge(selfIssue(144),selfDoc("plans/issue-144-target-architecture.md"),"Design evidence");
}
function selfIssueCards(owner){return SELFHOST.issues.filter(i=>get(selfIssue(i.number)).owner===owner).map(i=>'<div class="issuecard"><div class="inline">'+badge("GitHub "+i.state)+' '+btn(selfIssue(i.number),"#"+i.number+" · "+i.title)+'</div></div>').join("")}
function selfHostNode(o){
 const p=SELFHOST.packs.find(x=>selfKey(x)===o.id),m=p.manifest,local=ownerChildren(o.id);
 const imports=edges.filter(e=>e.to===o.id&&e.type==="Parent");
 const docLinks=local.filter(x=>x.kind==="Projection").map(x=>'<p>'+btn(x.id,x.record.path)+'</p>').join("");
 return '<div class="inline">'+badge("Read only")+badge(m.node.version)+badge("Frozen accepted baseline")+'</div><p class="lead">'+E(o.record.overview||(o.id===SELF_FW?"Framework development governs the design and implementation of ContextCanon itself.":"No local overview in source."))+'</p><p><a href="'+E(selfURL(SELFHOST.accepted,o.record.src.path))+'">Original authored source ↗</a> · <a href="'+E(selfURL(SELFHOST.accepted,o.record.official.path))+'">Official CONTEXT.md ↗</a></p>'+
 (o.id===SELF_GATE?heading("Develop ContextCanon")+callout("The Gateway routes work through a Topic; it has no normative Parents and no local Rules.")+'<p>'+btn(SELF_FW,"Open Framework Development")+'</p>':"")+
 (imports.length?heading("Inherits from")+imports.map(e=>'<p>'+btn(e.from)+' · '+btn(e.id,"Exact accepted import")+'</p>').join(""):"")+
 (o.id===SELF_FW?heading("Current design work")+callout("Phase 1 owner review completed; Phase 2 is a disposable design trial. No production implementation or architecture approval.")+'<p>'+btn("selfhost:decision:phase1")+' · '+btn(GUI_DRAFT,"GUI candidate Context")+'</p>'+selfIssueCards(o.id)+heading("Design areas — not automatically Context Nodes")+selfAreas.map(a=>'<p>'+btn("selfhost:area:"+a.id)+'</p>').join(""):"")+
 heading("Working documents")+docLinks+heading("Local Topics")+local.filter(x=>x.kind==="Topic").map(x=>'<p>'+btn(x.id)+'</p>').join("")+
 (imports.length?heading("Inherited rules")+imports.map(e=>'<h3>'+E(get(e.from).title)+'</h3>'+ownerChildren(e.from).filter(x=>x.kind==="Rule").map(x=>ruleDoc(x,true,true)).join("")).join(""):"")+
 heading("Local rules")+local.filter(x=>x.kind==="Rule").map(x=>ruleDoc(x,true,true)).join("")+
 '<details><summary>Exact package identity and authored source</summary>'+pre(JSON.stringify({commit:SELFHOST.accepted,sourceBlob:o.record.src.sha,manifestBlob:p.manifestSha,node:m.node,digests:m.digests},null,2))+pre(o.record.src.body)+'</details>';
}
function selfHostDetail(o){
 if(o.realIssue){const i=o.realIssue;return '<div class="inline">'+badge("GitHub "+i.state)+badge("Readiness not assessed")+'</div><p><a href="'+E(i.url)+'">Open authoritative Issue on GitHub ↗</a></p><p class="muted">Frozen issue body; no live sync, assignment, execution or status changes. Relationships below are proposed design links or actual document references, not verified GitHub dependencies.</p>'+heading("Issue description")+pre(i.body)+heading("Related design objects")+relations(o)}
 if(o.realDecision)return '<p class="lead">'+E(o.realDecision.body)+'</p><p class="muted">'+E(o.realDecision.date+" · "+o.realDecision.origin)+'</p>'+heading("What this enables")+'<p>'+btn(selfIssue(156))+'</p>';
 if(o.area)return '<p class="lead">'+E(o.area.note)+'</p>'+badge("Design area · no normative import")+heading("Related Issues")+o.area.issues.map(n=>'<p>'+btn(selfIssue(n))+'</p>').join("");
 if(o.kind==="Context")return selfHostNode(o);
 if(o.kind==="Topic")return '<p>'+E(o.topic.condition)+'</p>'+heading("Read targets")+list(o.topic.targets.map(t=>badge(t.intent)+' '+btn(t.kind==="context-node"?SELFHOST.packs.map(selfKey).find(k=>get(k).canonical===t.target_node_id):o.owner+"/resource/"+t.resource_id,t.locator)))+pre(JSON.stringify(o.topic,null,2));
 if(o.kind==="Resource")return '<p><a href="'+E(selfURL(o.resource.ref,o.resource.path))+'">Read exact packaged resource ↗</a></p><p class="muted">Resource body not embedded in this slice.</p>'+pre(o.resource.sha||"Manifest hash unavailable");
 if(o.kind==="Projection"){const d=o.record,ref=d.ref||SELFHOST.accepted;return '<div class="doctabs">'+action("show-information","Linked view",!S.fileExport)+action("show-export",o.title+".md",S.fileExport)+'</div><p class="muted">Read-only snapshot · '+E(ref.slice(0,8))+' · <a href="'+E(selfURL(ref,d.path))+'">Open exact original ↗</a></p>'+(S.fileExport?action("copy-export","Copy file text")+pre(d.body):heading("Related information")+(["PLAN","STATE"].includes(o.title)?selfIssueCards(SELF_FW)+'<p>'+btn("selfhost:decision:phase1")+'</p>':"")+'<p class="muted">The linked view is a preview, not a generated projection of these Issues.</p>'+pre(d.body))}
 return null;
}
