"""Local I3 HTTP adapter. It does not own project semantics or write authority.

Personal sources grant read-only access. Editing requires explicit grants. Refresh observes those
same workspaces, never discovers/fetches/adopts new ones. Requests are tied to
one immutable observation and bounded result pages. Loopback + exact Host,
same-origin checks and a per-process bearer protect the local HTTP boundary.
"""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import hmac
import json
from pathlib import Path
import secrets
from threading import RLock
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .application_api import ApplicationObservation, QueryScope
from .context_graph import observe_workspace
from .dependency_core import Availability, Coverage, GraphError, Direction, ObjectId
from .graph_cli import load_workspaces
from .parser import ContextCanonError
from .domain_commands import DomainCommands
from .model import TopicTarget
from .snapshot_engine import ObjectRef
from .typed_nodes import TypedNodeError
from . import work_status, import_findings, artifact_tracker, work_records, work_index, task_brief, task_records


class ProjectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    scope: str
    action: Literal["files", "reset-files", "adopt-files", "automatic", "manual", "preview-update", "update", "undo-update", "review", "apply", "onboard", "edit", "read", "cleanup", "restore", "recover", "forget"]
    name: str = ""
    destination: str = ""
    revision: str | None = None


class SourceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    location: str = Field(min_length=1, max_length=4096)
    ref: str = Field(default="", max_length=512)


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    observation: str = Field(min_length=64, max_length=64)
    operation: Literal["contexts", "nodes", "edges", "lookup", "detail", "search",
                       "navigate", "usages", "consumers", "document", "links", "download", "resolve-link", "effective-context", "effective-topic", "rule-explanation", "context-preview", "download-preview"]
    loaded: list[str] = Field(max_length=200)
    selected: list[str] | None = Field(default=None, max_length=200)
    current: str | None = Field(default=None, max_length=8192)
    address: str | None = Field(default=None, max_length=8192)
    text: str | None = Field(default=None, max_length=1000)
    kinds: list[str] | None = Field(default=None, max_length=32)
    roles: list[str] | None = Field(default=None, max_length=32)
    tree: bool = False
    effective_tree: bool = False
    incident: bool = False
    direction: Literal["outgoing", "incoming", "both"] = "both"
    offset: int = Field(default=0, ge=0, le=1_000_000)
    limit: int = Field(default=100, ge=1, le=250)

    @model_validator(mode="after")
    def valid(self):
        if len(set(self.loaded)) != len(self.loaded):
            raise ValueError("Duplicate loaded scopes")
        if self.operation in {"lookup", "detail", "navigate", "usages", "consumers", "document", "links", "download", "resolve-link", "effective-context", "effective-topic", "rule-explanation", "context-preview", "download-preview"} and not self.address:
            raise ValueError("Exact address or lookup term required")
        if self.operation in {"search", "resolve-link", "effective-topic"} and not self.text:
            raise ValueError("Search text required")
        return self


class AuthoringSelection(BaseModel):
    """Exact observed occurrence, not a client-selected owner path."""
    model_config = ConfigDict(extra="forbid", strict=True)
    observation: str = Field(min_length=64, max_length=64)
    loaded: list[str] = Field(max_length=200)
    address: str = Field(min_length=1, max_length=8192)


class ReferenceChoice(AuthoringSelection):
    contexts: bool = False
    name: str = ""
    document: str | None = Field(default=None, max_length=11200000)


class MoveRule(AuthoringSelection):
    direction: Literal["up", "down", "before", "after"]
    anchor: str | None = Field(default=None, min_length=1, max_length=8192)


class PasteRules(AuthoringSelection):
    sources: list[str] = Field(min_length=1, max_length=100)
    cut: bool


class RuleEdit(AuthoringSelection):
    title: str = Field(min_length=1, max_length=1000)
    statement: str = Field(min_length=1, max_length=16000)
    why: str = Field(min_length=1, max_length=16000)
    group: str = Field(min_length=1, max_length=1000)


class ExplanationEdit(AuthoringSelection):
    text: str | None = Field(min_length=1, max_length=16000)


class TargetEdit(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    kind: Literal["resource", "context-node"]
    intent: Literal["required", "optional"]
    locator: str = Field(min_length=1, max_length=4096)
    why: str | None = Field(default=None, min_length=1, max_length=8000)


class TopicEdit(AuthoringSelection):
    group: str | None = Field(default=None,max_length=200)
    title: str = Field(min_length=1, max_length=1000)
    condition: str = Field(min_length=1, max_length=16000)
    targets: list[TargetEdit] = Field(min_length=1, max_length=100)


class RevisionInput(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    sha256: str = Field(min_length=64,max_length=64,pattern=r"^[0-9a-f]{64}$")
    size: int = Field(ge=0)

    def ref(self):
        return ObjectRef(self.sha256,self.size)


class WorkSelection(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    owner: str = Field(min_length=1,max_length=1000)


class WorkRecord(WorkSelection):
    imports: RevisionInput | None
    artifacts: RevisionInput | None


class WorkDecision(WorkSelection):
    imports: RevisionInput
    finding: str = Field(min_length=66,max_length=66)
    observation: str = Field(min_length=64,max_length=64)
    disposition: Literal["plan-review","defer","dismiss","reopen"]
    actor: str = Field(min_length=1,max_length=1000)
    rationale: str = Field(min_length=1,max_length=16000)
    group: str | None = Field(default=None,max_length=256)


class ArtifactAssessment(WorkSelection):
    artifacts: RevisionInput
    identity: str = Field(min_length=1,max_length=128)
    finding: str = Field(min_length=67,max_length=67)
    disposition: Literal["compliant","inapplicable","needs-change"]
    actor: str = Field(min_length=1,max_length=1000)
    rationale: str = Field(min_length=1,max_length=16000)
    evidence_path: str = Field(min_length=1,max_length=4096)
    evidence: RevisionInput


class ArtifactRegistration(WorkSelection):
    artifacts: RevisionInput | None
    spec: dict


class WorkIndexRequest(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    loaded: list[str] = Field(max_length=200)
    owner_scope: str | None = None
    owner_node: str | None = None
    term: str = Field(default="",max_length=1000)
    kind: Literal["all","issue","decision"] = "all"
    decision_state: Literal["all","pending","answered","applied"] = "all"
    offset: int = Field(default=0,ge=0,le=1_000_000)
    limit: int = Field(default=100,ge=1,le=250)


class WorkRecordSelection(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    scope: str = Field(min_length=1,max_length=1000)
    loaded: list[str] = Field(max_length=200)


class WorkRecordCommand(WorkRecordSelection):
    expected: RevisionInput | None
    command: dict
    actor: str = Field(min_length=1,max_length=1000)
    rationale: str = Field(min_length=1,max_length=16000)


class TaskBriefSelection(WorkRecordSelection):
    issue: str = Field(min_length=1,max_length=128)
    inputs: list[str] = Field(max_length=100)


class TaskAction(WorkRecordCommand):
    pass


class TaskDraftSelection(WorkRecordSelection):
    identity: str = Field(min_length=1,max_length=128)
    summary: str = Field(min_length=1,max_length=16000)
    evidence_paths: list[str] = Field(max_length=100)
    unresolved_questions: list[str] = Field(max_length=100)


class EvidenceSelection(WorkRecordSelection):
    issue: str = Field(min_length=1,max_length=128)
    paths: list[str] = Field(max_length=100)


class KnowledgeRequest(WorkRecordSelection):
    command: dict


class GuidanceRequest(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    process: str = Field(min_length=1,max_length=64)
    state: str | None = Field(default=None,max_length=64)


class Session:
    """One observed snapshot, personal selections supplied per query."""
    def __init__(self, manifest, *, edit_scopes=(), processing_manifest=None, processing_routes=None, work_edit_scopes=(),
                 durable_edit_scopes=(), durable_work_scopes=()):
        self.profile = None
        if manifest is None:
            import os
            from .personal import Profile
            self.profile = Profile(Path(os.environ.get("CONTEXTCANON_PROFILE", Path.home() / ".contextcanon")))
            manifest = self.profile.file
            self.workspaces, self.unavailable, self.aliases = self.profile.load()
            if edit_scopes:
                raise GraphError("Personal inspection cannot grant edits")
        else:
            self.workspaces, self.unavailable, self.aliases = load_workspaces(manifest)
        self.registry_key = hashlib.sha256(str(Path(manifest).resolve()).encode('utf-8')).hexdigest()
        def source_key(value):
            return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()
        self.registration_keys = {scope: source_key([str(w.repo), str(w.control), str(w.store.root), list(w.paths)])
                                  for scope, w in self.workspaces.items()}
        self.registration_keys.update({c.scope: source_key(asdict(c)) for c in self.unavailable})
        self.edit_scopes = frozenset(edit_scopes)
        if not self.edit_scopes <= self.workspaces.keys():
            raise GraphError("Edit scope must be an explicitly authorized available workspace")
        self.processing, self.processing_unavailable, self.processing_routes = {}, (), ()
        if processing_manifest is not None:
            self.processing,self.processing_unavailable,_ = load_workspaces(processing_manifest)
            self.processing_routes=work_status.load_routes(processing_routes)
        elif processing_routes is not None:
            raise GraphError("Processing routes require an explicit processing manifest")
        self.work_edit_scopes=frozenset(work_edit_scopes)
        if not self.work_edit_scopes <= self.processing.keys():
            raise GraphError("Work edit scope requires explicit local processing workspace")
        self.durable_edit_scopes=frozenset(durable_edit_scopes)
        self.durable_work_scopes=frozenset(durable_work_scopes)
        if not self.durable_edit_scopes <= self.edit_scopes or not self.durable_work_scopes <= self.work_edit_scopes:
            raise GraphError("Durable write-through requires separate existing edit scope grants")
        self.lock = RLock()
        self.app = None
        self.identity = None
        self.refresh()

    def refresh(self):
        with self.lock:
            projections, unavailable = [], list(self.unavailable)
            for scope, workspace in sorted(self.workspaces.items()):
                try:
                    projections.append(observe_workspace(scope, workspace))
                except (ContextCanonError, OSError, ValueError) as exc:
                    unavailable.append(Coverage(scope, Availability.UNAVAILABLE,
                                                reason=str(exc)))
            from .context_graph import tree_metadata
            self.tree_metadata = {key: item for projection in projections
                                  for key, item in tree_metadata(projection).items()}
            if self.profile and not projections and not unavailable:
                self.identity = hashlib.sha256(b"empty profile").hexdigest()
                self.app = None
                return self.library()
            app = ApplicationObservation(projections, unavailable=unavailable,
                                         aliases=self.aliases)
            coverage = [asdict(c) for c in app.coverage]
            identity = hashlib.sha256(json.dumps(coverage, sort_keys=True,
                                                 ensure_ascii=False).encode()).hexdigest()
            self.app, self.identity = app, identity
            return self.library()

    def library(self):
        with self.lock:
            if self.identity is None:
                raise HTTPException(409, "Observation invalidated; refresh explicitly.")
            return {"tree_metadata": self.tree_metadata,
                    "sources": self.profile.info if self.profile else None,
                    "observation": self.identity, "editable_scopes": sorted(self.edit_scopes),
                    "processing_scopes":sorted(self.processing), "work_edit_scopes":sorted(self.work_edit_scopes),
                    "durable_edit_scopes":sorted(self.durable_edit_scopes),"durable_work_scopes":sorted(self.durable_work_scopes),
                    "processing_nodes":{scope:list(w.paths) for scope,w in self.processing.items()},
                    "registry_key": self.registry_key, "registration_keys": self.registration_keys,
                    **(self.app.contexts(self.app.all_loaded()) if self.app else
                       {"nodes": [], "coverage": [], "scope": {"loaded": [], "current": None}})}

    def work(self, data, operation="status"):
        with self.lock:
            if data.owner not in self.processing:
                raise GraphError("Owner is not in explicit processing manifest")
            if operation!="status" and data.owner not in self.work_edit_scopes:
                raise HTTPException(403,"Workspace is not enabled for project-owned work records")
            options={"unavailable":self.processing_unavailable,"routes":self.processing_routes}
            write_through=data.owner in self.durable_work_scopes
            try:
                if operation=="record":
                    result=work_status.record(self.processing,data.owner,
                        expected_imports=data.imports.ref() if data.imports else None,
                        expected_artifacts=data.artifacts.ref() if data.artifacts else None,write_through=write_through,**options)
                else:
                    if operation=="decide":
                        import_findings.decide(self.processing,data.owner,data.finding,expected=data.imports.ref(),
                            observation=data.observation,disposition=data.disposition,actor=data.actor,
                            rationale=data.rationale,group=data.group,write_through=write_through,**options)
                    elif operation=="register-artifact":
                        artifact_tracker.register(self.processing[data.owner],data.spec,
                            expected=data.artifacts.ref() if data.artifacts else None,write_through=write_through)
                    elif operation=="assess-artifact":
                        artifact_tracker.assess(self.processing[data.owner],data.identity,expected=data.artifacts.ref(),
                            finding=data.finding,disposition=data.disposition,actor=data.actor,
                            rationale=data.rationale,evidence_path=data.evidence_path,evidence_revision=data.evidence.ref(),write_through=write_through)
                    result=work_status.observe(self.processing,data.owner,**options)
                return {"work":result,"markdown":work_status.render(result)}
            except (ContextCanonError,OSError,ValueError,TypeError,KeyError) as exc:
                if str(exc).lower().startswith("stale") or "refresh first" in str(exc):
                    raise HTTPException(409,str(exc)) from exc
                raise GraphError(str(exc)) from exc

    def _work_view_workspace(self,data,*,write=False,processing=False):
        known=set(self.workspaces)|{c.scope for c in self.unavailable}
        if (len(set(data.loaded))!=len(data.loaded) or not set(data.loaded)<=known
                or data.scope not in data.loaded or data.scope not in self.workspaces):
            raise GraphError("Work selection outside explicitly loaded local scope")
        w=self.workspaces[data.scope]
        if processing or write:
            candidate=self.processing.get(data.scope)
            if candidate is None or (candidate.repo,candidate.control,candidate.store.root,candidate.paths)!=(w.repo,w.control,w.store.root,w.paths):
                raise HTTPException(403,"No matching explicit processing workspace for selected view")
            if write and data.scope not in self.work_edit_scopes:
                raise HTTPException(403,"Workspace is not enabled for project-owned work records")
        return w

    def work_index(self,data):
        with self.lock:
            return work_index.index(self.workspaces,unavailable=self.unavailable,**data.model_dump())

    def work_records(self,data,*,write=False,brief=False):
        with self.lock:
            w=self._work_view_workspace(data,write=write,processing=brief)
            try:
                if brief:
                    value=task_brief.brief(self.processing,data.scope,data.issue,inputs=data.inputs,
                        unavailable=self.processing_unavailable,routes=self.processing_routes)
                    return {"brief":value,"markdown":task_brief.render(value)}
                if write:
                    # External response recording is intentionally CLI-only in
                    # this GUI slice; do not accept fabricated evidence here.
                    if data.command.get("op")=="observe-external":
                        raise GraphError("Use explicit provider read CLI for exact evidence")
                    work_records.apply(w,data.command,expected=data.expected.ref() if data.expected else None,
                        actor=data.actor,rationale=data.rationale,write_through=data.scope in self.durable_work_scopes)
                value=work_records.observe(w)
                tasks=task_records.observe(w)
                candidate=self.processing.get(data.scope)
                matches=candidate is not None and (candidate.repo,candidate.control,candidate.store.root,candidate.paths)==(w.repo,w.control,w.store.root,w.paths)
                return {"records":value,"tasks":tasks,"editable":matches and data.scope in self.work_edit_scopes,
                        "processing":matches,"nodes":list(w.paths),
                        "markdown":{mode:work_records.render(value,mode) for mode in ("state","plan","history")}}
            except (ContextCanonError,OSError,ValueError,TypeError,KeyError,AttributeError) as exc:
                if str(exc).lower().startswith("stale"):
                    raise HTTPException(409,str(exc)) from exc
                raise GraphError(str(exc)) from exc

    def task_operation(self,data,operation):
        from . import work_closure
        with self.lock:
            w=self._work_view_workspace(data,write=operation=="apply",processing=True)
            options={"unavailable":self.processing_unavailable,"routes":self.processing_routes}
            try:
                if operation=="draft":
                    return {"result":task_records.result_draft(self.processing,data.scope,data.identity,
                        summary=data.summary,evidence_paths=data.evidence_paths,
                        unresolved_questions=data.unresolved_questions,**options)}
                if operation=="evidence":
                    issue=task_brief._find_issue(work_records.observe(w),data.issue)
                    return {"evidence":task_records.evidence_preview(w,issue["spec"],data.paths)}
                cmd=data.command
                op=cmd.get("op")
                opts={**options,"expected":data.expected.ref() if data.expected else None,
                      "actor":data.actor,"rationale":data.rationale,"write_through":data.scope in self.durable_work_scopes}
                if op=="prepare":
                    work_records.fields(cmd,"op id issue inputs brief_revision")
                    task_records.prepare(self.processing,data.scope,cmd["id"],cmd["issue"],inputs=cmd["inputs"],
                        expected_brief=cmd["brief_revision"],**opts)
                elif op=="submit":
                    work_records.fields(cmd,"op id result")
                    task_records.submit(self.processing,data.scope,cmd["id"],cmd["result"],**opts)
                elif op=="review":
                    work_records.fields(cmd,"op id disposition criteria")
                    task_records.review(self.processing,data.scope,cmd["id"],disposition=cmd["disposition"],
                        criteria=cmd["criteria"],**opts)
                elif op=="close":
                    work_records.fields(cmd,"op id criteria evidence task")
                    work_closure.close(self.processing,data.scope,cmd["id"],criteria=cmd["criteria"],
                        evidence=cmd["evidence"],task=cmd["task"],**opts)
                else:
                    raise GraphError("Unknown task operation")
                return {"records":work_records.observe(w),"tasks":task_records.observe(w)}
            except (ContextCanonError,OSError,ValueError,TypeError,KeyError,AttributeError) as exc:
                if str(exc).lower().startswith("stale"):
                    raise HTTPException(409,str(exc)) from exc
                raise GraphError(str(exc)) from exc

    def knowledge_operation(self,data,*,write=False,preview=False):
        from . import knowledge_records as knowledge
        with self.lock:
            w=self._work_view_workspace(data,write=write)
            try:
                candidate=self.processing.get(data.scope)
                matches=candidate is not None and (candidate.repo,candidate.control,candidate.store.root,candidate.paths)==(w.repo,w.control,w.store.root,w.paths)
                editable=matches and data.scope in self.work_edit_scopes
                authoring=editable and data.scope in self.edit_scopes
                if preview:
                    cmd=data.command
                    op=cmd.get("op")
                    if op=="file":
                        if not editable:
                            raise HTTPException(403,"Source capture preview requires explicit project-owned work grant")
                        work_records.fields(cmd,"op path")
                        return knowledge.preview_source(w,cmd["path"])
                    if op=="source":
                        work_records.fields(cmd,"op id revision")
                        return knowledge.read_source(w,cmd["id"],cmd["revision"])
                    if op=="excerpt":
                        work_records.fields(cmd,"op source revision start end")
                        return knowledge.excerpt_preview(w,cmd["source"],cmd["revision"],cmd["start"],cmd["end"])
                    if op=="authority":
                        if not authoring:
                            raise HTTPException(403,"Promotion requires separate Context authoring grant")
                        work_records.fields(cmd,"op id")
                        lesson=next((l for l in knowledge.observe(w)["lessons"] if l["id"]==cmd["id"]),None)
                        if lesson is None:
                            raise GraphError("Unknown lesson")
                        _,revisions=w.read_authorities()
                        return {"authority":asdict(revisions[w._node(lesson["owner"])]),"owner":lesson["owner"]}
                    raise GraphError("Unknown knowledge preview")
                if write:
                    cmd=data.command
                    write_through=data.scope in self.durable_work_scopes
                    options={"expected":data.expected.ref() if data.expected else None,"actor":data.actor,"rationale":data.rationale,"write_through":write_through}
                    if cmd.get("op") in ("prepare-promotion","apply-promotion"):
                        if not authoring:
                            raise HTTPException(403,"Promotion requires separate Context authoring grant")
                        if write_through != (data.scope in self.durable_edit_scopes):
                            raise GraphError("Promotion requires both durable Context and Work grants, or neither")
                        if cmd["op"]=="prepare-promotion":
                            work_records.fields(cmd,"op id authority rule_id")
                            knowledge.prepare_promotion(w,cmd["id"],authority=ObjectRef(**cmd["authority"]),rule_id=cmd["rule_id"],**options)
                        else:
                            work_records.fields(cmd,"op id")
                            # Invalidate cached normative observation before attempting
                            # the write; even an interrupted outcome may have changed it.
                            self.identity=None
                            knowledge.apply_promotion(w,cmd["id"],**options)
                            self.refresh()
                    else:
                        knowledge.apply(w,cmd,**options)
                view=knowledge.observe(w)
                tasks=task_records.observe(w)
                return {"knowledge":view,"editable":editable,"authoring":authoring,"nodes":list(w.paths),
                        "tasks":tasks,"markdown":knowledge.render(view)}
            except (ContextCanonError,OSError,ValueError,TypeError,KeyError,AttributeError) as exc:
                if str(exc).lower().startswith("stale"):
                    raise HTTPException(409,str(exc)) from exc
                raise GraphError(str(exc)) from exc

    def publication(self, scope, *, publish=False, reviewed=None, adopt=False):
        if not self.profile or self.profile.sources[scope].get("on_demand"):
            return
        from .generated_files import maintain
        info = self.profile.info[scope]
        try:
            result = maintain(self.workspaces[scope], self.profile.home,
                              publish=publish, reviewed=reviewed, adopt=adopt)
            info["outputs"] = result
            if result["changes"]:
                if result["drift"]:
                    return "Generated files changed outside ContextCanon. Review changes in Workspace or Library."
                return "Review existing files in Workspace or Library before saving."
        except (OSError, ContextCanonError, ValueError) as exc:
            info["outputs"] = {"error": str(exc)}
            return "Generated files need attention: " + str(exc)

    def check_publication(self, scope):
        if self.profile and scope in self.edit_scopes:
            warning = self.publication(scope)
            if warning:
                raise GraphError(warning)

    def _authoring_selection(self, edit, kind, create):
        if edit.observation != self.identity:
            raise HTTPException(409, "Observation changed. Refresh before editing.")
        loaded = frozenset(edit.loaded)
        if len(loaded) != len(edit.loaded) or not loaded <= {c.scope for c in self.app.coverage}:
            raise GraphError("Invalid selected loaded scopes")
        selected = self.app.detail(QueryScope(loaded), edit.address)
        n = selected["node"]
        if n["scope"] not in self.edit_scopes:
            raise HTTPException(403, "Workspace is not enabled for authoring")
        if create:
            if n["kind"] != "context" or n["role"] != "current":
                raise GraphError("Creation requires an exact current authored Context")
            owner = selected
        else:
            if n["kind"] != kind or n["role"] != "local" or not n["owner_occurrence"]:
                raise GraphError("Only an exact authored local " + kind.title() + " can be edited")
            scope = self.app.current_context(n["owner_occurrence"])
            owner = self.app.detail(scope, n["owner_occurrence"])
        return selected, owner, DomainCommands(self.workspaces[n["scope"]],project_owned=n["scope"] in self.durable_edit_scopes), ObjectRef(**owner["detail"]["authority_revision"])

    @staticmethod
    def _authoring_error(exc):
        if isinstance(exc, TypedNodeError) and str(exc).startswith(("Stale typed authority revision", "Stale workspace revision")):
            raise HTTPException(409, "Authority changed outside this observation. Refresh before editing.") from exc
        raise GraphError(str(exc)) from exc

    def topic_draft(self, edit: AuthoringSelection):
        with self.lock:
            selected, owner, command, expected = self._authoring_selection(edit, "topic", False)
            try:
                topic = command.local_topic(owner["detail"]["path"], expected=expected,
                                            topic_id=selected["detail"]["id"])
            except ContextCanonError as exc:
                self._authoring_error(exc)
            return {"title": topic.title, "condition": topic.condition,
                    **({"group": topic.group} if hasattr(topic, "group") else {}),
                    "targets": [{"kind": t.kind, "locator": t.locator, "intent": t.intent,
                                 "why": t.why} for t in topic.targets]}

    def edit_rule(self, edit: RuleEdit, *, create=False):
        return self._edit_element(edit, "rule", create)

    def edit_topic(self, edit: TopicEdit, *, create=False):
        return self._edit_element(edit, "topic", create)

    def edit_explanation(self, edit: ExplanationEdit):
        return self._edit_element(edit, "rule", False, explanation=True)

    def _edit_element(self, edit, kind, create, *, explanation=False):
        with self.lock:
            selected, owner, command, expected = self._authoring_selection(edit, kind, create)
            n = selected["node"]
            path = owner["detail"]["path"]
            self.check_publication(n["scope"])
            try:
                if explanation:
                    identity = selected["detail"]["id"]
                    receipt = command.put_explanation(path, expected=expected, rule_id=identity, text=edit.text)
                elif kind == "topic":
                    identity, receipt = command.author_topic(
                        path, expected=expected, topic_id=None if create else selected["detail"]["id"],
                        title=edit.title, condition=edit.condition, group=edit.group,
                        targets=tuple(TopicTarget(**t.model_dump()) for t in edit.targets))
                else:
                    fields = edit.model_dump(include={"title", "statement", "why", "group"})
                    if create:
                        identity, receipt = command.create_rule(path, expected=expected, **fields)
                    else:
                        identity = selected["detail"]["id"]
                        receipt = command.put_rule(path, expected=expected, rule_id=identity, **fields)
                saved_object = ObjectId(kind, owner["detail"]["node"]["id"], identity).address
            except ContextCanonError as exc:
                self._authoring_error(exc)

            # A returned receipt means the edit completed. Refresh is a
            # separate operation; never describe a committed edit as rejected.
            self.identity = None
            warning = self.publication(n["scope"], publish=True)
            result = {"status": "saved", "receipt": receipt, "library": None,
                      "saved_node": None, "warning": warning,
                      "local_invalidation": command.last_local_invalidation if command.project_owned else None}
            try:
                library = self.refresh()
                result["library"] = library
                owners = [v for v in library["nodes"]
                          if v["scope"] == n["scope"] and v["object"] == owner["node"]["object"]]
                if len(owners) != 1:
                    result["warning"] = "Saved, but the edited Context is not observable. Refresh explicitly."
                    return result
                fresh = self.app.current_context(owners[0]["address"])
                actual_owner = self.app.detail(fresh, owners[0]["address"])
                if actual_owner["detail"]["authority_revision"] != receipt["replacement"]:
                    result["warning"] = "Saved, but the authority changed again. Refresh and inspect."
                    return result
                matches = [v for v in self.app.nodes(fresh, kinds=frozenset((kind,)),
                                                    roles=frozenset(("local",)))["nodes"]
                           if v["object"] == saved_object]
                if len(matches) == 1:
                    result["saved_node"] = matches[0]
                else:
                    result["warning"] = "Saved, but the authored object cannot be uniquely observed."
            except (ContextCanonError, OSError, ValueError) as exc:
                result["warning"] = "Saved; refresh failed: " + str(exc)
            return result

    def query(self, query: Query):
        with self.lock:
            if query.observation != self.identity:
                raise HTTPException(409, "Observation changed. Refresh Library and select exact revision again.")
            app = self.app
            if app is None:
                raise GraphError("Add a source first")
            loaded = frozenset(query.loaded)
            if not loaded <= {c.scope for c in app.coverage}:
                raise GraphError("Query scope exceeds authorized observation")
            if query.current is not None:
                scope = app.current_context(query.current)
                if not scope.loaded <= loaded:
                    raise GraphError("Current Context is outside the selected loaded scopes")
            else:
                owners = None if query.selected is None else frozenset(
                    app.current_context(address).current for address in query.selected)
                scope = QueryScope(loaded, selected=owners)
            kinds = frozenset(query.kinds) if query.kinds is not None else None
            roles = frozenset(query.roles) if query.roles is not None else None
            op = query.operation
            if op == "contexts":
                result = app.contexts(scope)
            elif op == "nodes":
                result = app.nodes(scope, kinds=kinds, roles=roles, tree=query.tree)
                if query.effective_tree:
                    result["nodes"] = [n for n in result["nodes"] if
                        (n["role"] in ("local", "inherited") and n["kind"] in ("rule", "topic"))
                        or (n["role"] in ("current", "accepted-parent", "accepted-reference") and n["kind"] == "context")]
            elif op == "edges":
                result = app.edges(scope, kinds=kinds, incident=query.incident)
            elif op == "lookup":
                result = app.lookup(scope, query.address)
            elif op == "detail":
                result = app.detail(scope, query.address)
            elif op == "rule-explanation":
                result = app.rule_explanation(scope, query.address)
            elif op == "context-preview":
                result = app.context_preview(scope, query.address)
            elif op == "download-preview":
                return Response(app.context_preview_bytes(scope, query.address),
                                media_type="application/octet-stream",
                                headers={"Content-Disposition": "attachment"})
            elif op == "effective-context":
                result = app.effective_context(scope, query.address)
            elif op == "effective-topic":
                result = app.effective_topic(scope, query.address, query.text)
            elif op == "document":
                result = app.document(scope, query.address)
            elif op == "links":
                result = app.links(scope, query.address, kinds=kinds)
            elif op == "resolve-link":
                result = app.resolve_document_link(scope, query.address, query.text)
            elif op == "download":
                # Always attachment/octet-stream, never execute untrusted HTML.
                content = app.document_bytes(scope, query.address)
                return Response(content, media_type="application/octet-stream",
                                headers={"Content-Disposition": "attachment"})
            elif op == "search":
                # Shared API owns search semantics. Limit scan results; expose
                # a bound rather than silently claiming an exhaustive result.
                result = app.search(scope, query.text, kinds=kinds,
                                    limit=min(query.offset + query.limit + 1, 10000))
            elif op == "usages":
                result = app.usages(scope, query.address)
            elif op == "navigate":
                result = app.navigate(scope, query.address, direction=Direction(query.direction),
                                      kinds=kinds, max_depth=10, max_nodes=250, max_edges=1000)
            else:
                result = app.consumers(scope, query.address)
            field = ("links" if "links" in result else "nodes" if "nodes" in result else
                     "edges" if "edges" in result and op != "navigate" else None)
            if field:
                values = result[field]
                offset = query.offset
                reveal = None
                if op == "nodes" and query.address is not None:
                    indices = [i for i, node in enumerate(values) if node["address"] == query.address]
                    if len(indices) == 1:
                        offset = (indices[0] // query.limit) * query.limit
                        reveal = "found"
                    else:
                        reveal = "not-in-view"
                end = offset + query.limit
                result[field] = values[offset:end]
                result["page"] = {"offset": offset, "limit": query.limit,
                                  "observed_count": len(values),
                                  "has_more": end < len(values) or bool(result.get("truncated"))}
                if reveal is not None:
                    result["page"]["reveal"] = reveal
                if op == "search" and end >= 10000:
                    result["page"]["has_more"] = False
                    result["page"]["search_bound_reached"] = bool(result.get("truncated"))
            return {"observation": self.identity, **result}


def create_app(manifest: Path, *, host: str, token: str, assets: Path | None = None, edit_scopes=(),
               processing_manifest=None, processing_routes=None, work_edit_scopes=(), durable_edit_scopes=(), durable_work_scopes=()):
    if not token or len(token) < 32:
        raise ValueError("A strong per-process GUI session token is required")
    if not host.startswith("127.0.0.1:") or not host.split(":")[-1].isdigit():
        raise ValueError("Only explicit IPv4 loopback binding is supported")
    origin = "http://" + host
    session = Session(manifest, edit_scopes=edit_scopes, processing_manifest=processing_manifest,
                      processing_routes=processing_routes,work_edit_scopes=work_edit_scopes,
                      durable_edit_scopes=durable_edit_scopes,durable_work_scopes=durable_work_scopes)
    from contextlib import asynccontextmanager

    @asynccontextmanager
    async def lifespan(app):
        try:
            yield
        finally:
            if session.profile:
                session.profile.runtime.cleanup()

    app = FastAPI(title="ContextCanon local Application API", version="1", lifespan=lifespan,
                  docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def boundary(request: Request, call_next):
        if request.headers.get("host") != host:
            return JSONResponse({"detail": "Invalid local Host"}, status_code=403)
        if request.headers.get("origin") not in (None, origin):
            return JSONResponse({"detail": "Invalid request Origin"}, status_code=403)
        if request.url.path.startswith("/api/"):
            supplied = request.headers.get("authorization", "")
            if not hmac.compare_digest(supplied.encode(), ("Bearer " + token).encode()):
                return JSONResponse({"detail": "Local session authentication required"}, status_code=401)
            if request.method == "POST":
                if request.headers.get("content-type", "").split(";")[0] != "application/json":
                    return JSONResponse({"detail": "JSON request required"}, status_code=415)
                # The server binds only loopback; reject large query bodies
                # before Pydantic parsing, including chunked transfer.
                length = request.headers.get("content-length")
                if length is None or not length.isdigit() or int(length) > (11220000 if request.url.path == "/api/v1/reference-choices" else 65536):
                    return JSONResponse({"detail": "Bounded Content-Length required"}, status_code=413)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; font-src 'self' data:; connect-src 'self'; "
            "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        return response

    @app.exception_handler(GraphError)
    async def graph_error(request, exc):
        return JSONResponse({"detail": str(exc)}, status_code=422)

    @app.get("/api/v1/library")
    def library():
        return session.library()

    reviews = {}

    def reload_profile():
        from .personal import Profile
        profile = Profile(session.profile.home)
        session.workspaces, session.unavailable, session.aliases = profile.load()
        previous = session.profile
        session.profile = profile
        reviews.clear()
        session.edit_scopes = session.durable_edit_scopes = frozenset()
        previous.runtime.cleanup()
        return session.refresh()

    if session.profile:
        @app.post("/api/v1/folders")
        def folders(data: SourceRequest):
            from .gui_choices import folders as list_folders
            try:
                return list_folders(data.location)
            except (ContextCanonError, OSError, ValueError) as exc:
                raise GraphError(str(exc)) from exc

        @app.post("/api/v1/choose-folder")
        def choose_folder():
            from .folder_dialog import choose_folder as pick
            return {"path": pick()}

        @app.post("/api/v1/project")
        def project(data: ProjectRequest):
            from . import project_upgrade
            from .personal import prepare_project, publish_project, start_onboarding
            from .typed_layout import projection_layout
            with session.lock:
                profile = session.profile
                scope = data.scope
                if scope in profile.sources and data.action == "forget":
                    if profile.sources[scope].get("runtime"):
                        raise GraphError("Preserve the originating editing profile for recovery")
                    profile.save({k: v for k, v in profile.sources.items() if k != scope})
                    return reload_profile()
                if scope not in profile.sources or profile.sources[scope]["revision"]:
                    raise GraphError("Use a registered local project")
                try:
                    if data.action == "recover":
                        profile.recover(scope)
                        return reload_profile()
                    if data.action == "onboard":
                        return {"plan": start_onboarding(profile, scope)}
                    if data.action == "undo-update":
                        root = Path(profile.sources[scope]["root"])
                        if data.revision is None:
                            result = project_upgrade.recovery_review(profile.home, root)
                            key = secrets.token_hex(32)
                            reviews[key] = {"scope": scope, "restore": result["revision"]}
                            return {**result, "revision": key}
                        review = reviews.pop(data.revision, None)
                        if not review or review["scope"] != scope or not review.get("restore"):
                            raise GraphError("Preview restoration first.")
                        project_upgrade.recover(profile.home, root, review["restore"])
                        return reload_profile()
                    if data.action in ("review", "preview-update"):
                        review = prepare_project(profile, scope, data.name.strip())
                        key = secrets.token_hex(32)
                        preview = {"revision": key, "nodes": review["nodes"], "warnings": review["warnings"]}
                        if data.action == "preview-update":
                            if review["create"]:
                                raise GraphError("Open an existing project first.")
                            preview["files"] = project_upgrade.review_files(review)
                        reviews[key] = review
                        return preview
                    if data.action == "update":
                        review = reviews.pop(data.revision, None)
                        if not review or review["scope"] != scope or not review.get("files") or data.destination:
                            raise GraphError("Preview this project update first.")
                        project_upgrade.apply(profile, review)
                        return reload_profile()
                    if data.action == "apply":
                        review = reviews.get(data.revision)
                        if not review or review["scope"] != scope or "repo" not in review or "files" in review:
                            raise GraphError("Review the project again")
                        target = publish_project(profile, review, data.destination, keep_original=True)
                        result = reload_profile()
                        result["replacement"] = next(k for k, source in session.profile.sources.items()
                                                     if source["root"] == str(target))
                        return result
                    if scope not in session.workspaces or profile.info[scope].get("mode") != "YAML":
                        raise GraphError("Open verified YAML before editing")
                    if data.action in ("manual", "automatic"):
                        profile.save({**profile.sources, scope: {**profile.sources[scope],
                                     "on_demand": data.action == "manual"}})
                        return reload_profile()
                    if data.action in ("files", "reset-files", "adopt-files"):
                        if data.action != "files" and (not data.revision or scope not in session.edit_scopes):
                            raise GraphError("Enable editing and review generated files first")
                        session.publication(scope, publish=data.action != "files", reviewed=data.revision,
                                            adopt=data.action == "adopt-files")
                        return session.library()
                    if data.action == "read":
                        session.edit_scopes -= {scope}
                        session.durable_edit_scopes -= {scope}
                        return session.library()
                    if data.action == "edit":
                        if scope not in session.edit_scopes:
                            session.workspaces[scope] = profile.edit_runtime(scope, session.workspaces[scope])
                        session.edit_scopes |= {scope}
                        session.durable_edit_scopes |= {scope}
                        session.publication(scope, publish=True)
                        return session.library()
                    mode = "on-demand" if data.action == "cleanup" else "compatibility"
                    result = projection_layout(session.workspaces[scope], mode, expected=data.revision)
                    if result["applied"]:
                        profile.save({**profile.sources, scope: {**profile.sources[scope],
                                     "on_demand": data.action == "cleanup"}})
                        return reload_profile()
                    return result
                except (OSError, ContextCanonError, ValueError) as exc:
                    raise GraphError(str(exc)) from exc

        @app.post("/api/v1/sources")
        def add_source(data: SourceRequest):
            with session.lock:
                try:
                    session.profile.add(data.location, data.ref)
                    return reload_profile()
                except (OSError, ContextCanonError, ValueError) as exc:
                    raise GraphError(str(exc)) from exc

    @app.post("/api/v1/refresh")
    def refresh():
        with session.lock:
            return reload_profile() if session.profile else session.refresh()

    @app.post("/api/v1/query")
    def query(data: Query):
        return session.query(data)

    @app.post("/api/v1/guidance")
    def guidance_endpoint(data: GuidanceRequest):
        from .process_guidance import describe
        return describe(data.process,data.state)

    @app.post("/api/v1/work-index")
    def work_index_endpoint(data: WorkIndexRequest):
        return session.work_index(data)

    @app.post("/api/v1/work-records")
    def work_records_endpoint(data: WorkRecordSelection):
        return session.work_records(data)

    @app.post("/api/v1/work-record-apply")
    def work_record_apply(data: WorkRecordCommand):
        return session.work_records(data,write=True)

    @app.post("/api/v1/knowledge-records")
    def knowledge_records_endpoint(data: WorkRecordSelection):
        return session.knowledge_operation(data)

    @app.post("/api/v1/knowledge-preview")
    def knowledge_preview_endpoint(data: KnowledgeRequest):
        return session.knowledge_operation(data,preview=True)

    @app.post("/api/v1/knowledge-apply")
    def knowledge_apply_endpoint(data: WorkRecordCommand):
        return session.knowledge_operation(data,write=True)

    @app.post("/api/v1/task-action")
    def task_action(data: TaskAction):
        return session.task_operation(data,"apply")

    @app.post("/api/v1/task-result-draft")
    def task_result_draft(data: TaskDraftSelection):
        return session.task_operation(data,"draft")

    @app.post("/api/v1/work-evidence-preview")
    def work_evidence_preview(data: EvidenceSelection):
        return session.task_operation(data,"evidence")

    @app.post("/api/v1/task-brief")
    def task_brief_endpoint(data: TaskBriefSelection):
        return session.work_records(data,brief=True)

    @app.post("/api/v1/work-status")
    def work_status_endpoint(data: WorkSelection):
        return session.work(data)

    @app.post("/api/v1/work-record")
    def work_record(data: WorkRecord):
        return session.work(data,"record")

    @app.post("/api/v1/work-decide")
    def work_decide(data: WorkDecision):
        return session.work(data,"decide")

    @app.post("/api/v1/work-register-artifact")
    def work_register_artifact(data: ArtifactRegistration):
        return session.work(data,"register-artifact")

    @app.post("/api/v1/work-assess-artifact")
    def work_assess_artifact(data: ArtifactAssessment):
        return session.work(data,"assess-artifact")

    @app.post("/api/v1/edit-rule")
    def edit_rule(data: RuleEdit):
        return session.edit_rule(data)

    @app.post("/api/v1/create-rule")
    def create_rule(data: RuleEdit):
        return session.edit_rule(data, create=True)

    @app.post("/api/v1/edit-explanation")
    def edit_explanation(data: ExplanationEdit):
        return session.edit_explanation(data)

    @app.post("/api/v1/topic-draft")
    def topic_draft(data: AuthoringSelection):
        return session.topic_draft(data)

    @app.post("/api/v1/edit-topic")
    def edit_topic(data: TopicEdit):
        return session.edit_topic(data)

    @app.post("/api/v1/create-topic")
    def create_topic(data: TopicEdit):
        return session.edit_topic(data, create=True)

    @app.post("/api/v1/reference-choices")
    def reference_choices(data: ReferenceChoice):
        from .gui_choices import choices, import_document
        with session.lock:
            _, owner, command, expected = session._authoring_selection(data, "topic", True)
            path = owner["detail"]["path"]
            try:
                if data.document is not None:
                    if not session.profile:
                        raise GraphError("Import a document only from an editable personal project")
                    session.check_publication(owner["node"]["scope"])
                    command._node(path, expected)
                    return {"items": [import_document(command.workspace, path, data.name, data.document)]}
                return {"items": choices(command.workspace, path, data.contexts)}
            except (ContextCanonError, OSError, ValueError) as exc:
                raise GraphError(str(exc)) from exc

    @app.post("/api/v1/move-rule")
    def move_rule(data: MoveRule):
        with session.lock:
            selected, owner, command, expected = session._authoring_selection(data, "rule", False)
            anchor = None
            if data.anchor is not None:
                other, parent, _, _ = session._authoring_selection(
                    data.model_copy(update={"address": data.anchor}), "rule", False)
                if owner["node"]["address"] != parent["node"]["address"]:
                    raise GraphError("Reorder Rules within the same Node")
                anchor = other["detail"]["id"]
            try:
                session.check_publication(owner["node"]["scope"])
                command.move_rule(owner["detail"]["path"], expected=expected,
                                  rule_id=selected["detail"]["id"], direction=data.direction, anchor=anchor)
            except ContextCanonError as exc:
                session._authoring_error(exc)
            session.publication(owner["node"]["scope"], publish=True)
            session.identity = None
            return session.refresh()

    @app.post("/api/v1/paste-rules")
    def paste_rules(data: PasteRules):
        with session.lock:
            if session.identity != data.observation or session.app is None:
                raise HTTPException(409, "Refresh before pasting")
            scope = QueryScope(frozenset(data.loaded))
            dest = session.app.detail(scope, data.address)
            create = dest["node"]["kind"] == "context"
            selected, owner, command, expected = session._authoring_selection(data, "rule", create)
            rules = []
            try:
                for address in data.sources:
                    item = session.app.detail(scope, address)
                    n = item["node"]
                    if n["kind"] != "rule" or n["role"] != "local":
                        raise GraphError("Choose local Rules")
                    if data.cut and n["owner_occurrence"] != owner["node"]["address"]:
                        raise GraphError("Cut stays in one Context. Copy to create independent Rules.")
                    source = session.app.detail(scope, n["owner_occurrence"])
                    reader = DomainCommands(session.workspaces[n["scope"]])
                    authority = reader._node(source["detail"]["path"],
                                             ObjectRef(**source["detail"]["authority_revision"]))
                    rules.append(next(r for r in authority.rules if r.id == item["detail"]["id"]))
                session.check_publication(owner["node"]["scope"])
                command.paste_rules(owner["detail"]["path"], expected=expected, rules=rules,
                                    cut=data.cut, before=None if create else selected["detail"]["id"])
            except ContextCanonError as exc:
                session._authoring_error(exc)
            session.publication(owner["node"]["scope"], publish=True)
            session.identity = None
            return session.refresh()

    @app.get("/api/v1/openapi")
    def openapi():
        return app.openapi()

    if assets is not None:
        assets = assets.resolve(strict=True)
        if not (assets / "index.html").is_file() or not (assets / "assets").is_dir():
            raise ValueError("Built GUI assets are missing; build the frontend first")
        app.mount("/assets", StaticFiles(directory=assets / "assets", follow_symlink=False),
                  name="assets")

        @app.get("/")
        def index():
            return FileResponse(assets / "index.html")
    return app


def launch(manifest, *, port=8765, assets=None, edit_scopes=(), processing_manifest=None, processing_routes=None,work_edit_scopes=(),durable_edit_scopes=(),durable_work_scopes=()):
    import sys
    import uvicorn
    import socket
    try:
        listener = socket.create_server(("127.0.0.1", port))
    except OSError as exc:
        raise OSError(f"Cannot open local port {port}. Check for an existing ContextCanon "
                      f"window or server before starting again. ({exc})") from exc
    with listener:
        host = f"127.0.0.1:{port}"
        token = secrets.token_urlsafe(32)
        if assets is None:
            assets = Path(__file__).parent / "data" / "gui"
        print("Loading explicitly authorized Context observations...", file=sys.stderr, flush=True)
        app = create_app(manifest, host=host, token=token, assets=assets, edit_scopes=edit_scopes,
                         processing_manifest=processing_manifest,processing_routes=processing_routes,work_edit_scopes=work_edit_scopes,
                         durable_edit_scopes=durable_edit_scopes,durable_work_scopes=durable_work_scopes)
        # Fragment never enters HTTP request logs. Browser exchanges it for a
        # per-tab sessionStorage bearer and removes it from the visible route.
        print(f"Open ContextCanon in your browser: http://{host}/#session={token}", flush=True)
        config = uvicorn.Config(app, host="127.0.0.1", port=port, proxy_headers=False,
                                access_log=False, server_header=False)
        uvicorn.Server(config).run(sockets=[listener])
