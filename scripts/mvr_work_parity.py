"""Real #157/#158 cross-project review, adoption and artifact assessment.

The I0 corpus remains frozen. Supplement it with the exact accepted Linux #17
commit for the real progress implementation/test. All writes and publication
simulation are disposable local Git commits; no live source or consumer
repository is modified. No host service, network or model execution in tests.
"""
from dataclasses import asdict
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from contextcanon import artifact_tracker as tracker, import_findings as findings, work_status, local_invalidation
from contextcanon import work_records as work, task_records as tasks, task_brief, work_closure, knowledge_records
from contextcanon.compiler import discover_nodes
from contextcanon.domain_commands import DomainCommands
from contextcanon.durable_workspace import checkpoint, restore_checkpoint, DIRECTORY
from contextcanon.package import artifact_files
from contextcanon.reconciliation import MonitorRoute, reconcile
from contextcanon.snapshot_engine import LocalObjectStore, ObjectRef
from contextcanon.typed_nodes import NODE_FILE, NodeAuthority, TypedNodeError
from contextcanon.typed_workspace import TypedWorkspace
from contextcanon.versioning import minimum_patch_bump
from scripts.mvr_corpus import checkout_raw, freeze, git, verify
from scripts.mvr_corpus_ci import REGISTRY, acquire

PROVIDER = "nodes/library/development-workflow"
GITHUB = "nodes/library/github"
RULE = "CCW-018"
SUPPLEMENT = {"id":"ai-workstation-linux-pr17",
              "repository":"SomeSunlight/ai-workstation-linux",
              "commit":"356422e269ea428bea1b88d22e3abb4d7a3b7d5e"}


def open_case(source, case, root):
    verify(source,case["commit"])
    folder=root/case["id"]
    folder.mkdir()
    repo=folder/"r"
    checkout_raw(source/"repository.git",repo,case["commit"])
    control,store=folder/"c",folder/"s"
    control.mkdir()
    store.mkdir()
    paths=[p.relative_to(repo).as_posix() for p in discover_nodes(repo)]
    w=TypedWorkspace(repo,control,LocalObjectStore(store),node_paths=paths)
    w.prepare()
    w.activate()
    return w


def packages(w):
    return {p.relative_to(w.repo).as_posix():artifact_files(c) for p,c in w.build().items()}


def authority(w,path):
    return ObjectRef.of((w.repo/path/NODE_FILE).read_bytes())


def current_row(report,scope,provider):
    return next(r for r in report["imports"] if r["consumer"]["scope"]==scope
                and r["consumer"]["path"]=="." and r["provider_id"]==provider)


def has_rule_delta(row):
    return any(c["kind"]=="rule" and c["id"]==RULE and c["change"]=="added" for c in row["changes"])


def commit(repo,message):
    git(repo,"-c","core.autocrlf=false","add","-A")
    git(repo,"-c","user.name=Disposable fixture","-c","user.email=fixture@example.invalid","commit","-qm",message)
    return git(repo,"rev-parse","HEAD").decode().strip()


def export_fixture(root,candidate):
    """Exact sealed artifact bytes in a LOCAL disposable candidate commit.

    Origin metadata matches the observed consumer transport policy only to
    exercise its existing local provenance validator. It is not evidence that
    this commit exists at the real URL; no network operation uses this remote.
    """
    repo=root/"_temp/context-canon"
    repo.mkdir(parents=True)
    git(repo,"init","-q")
    git(repo,"remote","add","origin","https://github.com/SomeSunlight/context-canon.git")
    (repo/".gitattributes").write_bytes(b"* -text -filter -ident\n")
    built=candidate.build()
    for rel in (PROVIDER,GITHUB):
        for name,content in artifact_files(built[candidate.repo/rel]).items():
            path=repo/rel/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(content)
    commit(repo,"Disposable unpublished candidate package vector")
    return repo


def register(w,origin,identity,path,title):
    current=tracker.observe(w)
    rev=current["ledger_revision"]
    return tracker.register(w,{"id":identity,"owner":".","source":{"kind":"rule","origin":origin,"rule":RULE},
                       "dependent":path,"relation":"implements","title":title},
                       expected=ObjectRef(**rev) if rev else None)


def assess(w,identity,disposition,rationale,evidence,*,write_through=False):
    view=tracker.observe(w)
    row=next(r for r in view["tracks"] if r["spec"]["id"]==identity)
    assert row["status"]=="not-assessed"
    result=tracker.assess(w,identity,expected=ObjectRef(**view["ledger_revision"]),
             finding=row["finding"],disposition=disposition,actor="Disposable explicit audit fixture",
             rationale=rationale,evidence_path=evidence,
             evidence_revision=ObjectRef.of((w.repo/evidence).read_bytes()),write_through=write_through)
    observed=next(r for r in result["tracks"] if r["spec"]["id"]==identity)
    assert observed["status"]==disposition
    assert (observed["confirmed"] is not None)==(disposition in ("compliant","inapplicable"))
    return result


def prove(corpus,root):
    registry=json.loads(REGISTRY.read_text(encoding="utf-8"))["cases"]
    cases={c["id"]:c for c in registry}
    # Additional exact accepted implementation evidence, not a changed I0 oracle.
    supplemental=root/"linux-pr17.source.git"
    acquire(SUPPLEMENT,supplemental)
    frozen=root/"linux-pr17.frozen"
    freeze(supplemental,frozen,SUPPLEMENT["commit"])
    inputs={name:(corpus/name,cases[name]) for name in
            ("operator-progress-candidate","llama-dispatcher","ai-workstation")}
    inputs[SUPPLEMENT["id"]]=(frozen,SUPPLEMENT)
    workspaces={name:open_case(source,case,root) for name,(source,case) in inputs.items()}
    candidate=workspaces["operator-progress-candidate"]
    provider=candidate.build()[candidate.repo/PROVIDER]
    origin=provider.metadata.id
    github_id=candidate.build()[candidate.repo/GITHUB].metadata.id
    api=DomainCommands(candidate)
    version=minimum_patch_bump(provider.metadata.version)
    assert version
    api.set_version(PROVIDER,expected=authority(candidate,PROVIDER),version=version)
    targets={"llama-dispatcher":(github_id,GITHUB),
             "ai-workstation":(origin,PROVIDER),SUPPLEMENT["id"]:(origin,PROVIDER)}
    routes=[MonitorRoute(name,".",provider_id,"operator-progress-candidate",path)
            for name,(provider_id,path) in targets.items()]
    original={name:packages(workspaces[name]) for name in targets}
    before=reconcile(workspaces,routes=routes)
    assert not has_rule_delta(current_row(before,"llama-dispatcher",github_id)), "Unaccepted transitive rule leaked"
    for name in ("ai-workstation",SUPPLEMENT["id"]):
        assert has_rule_delta(current_row(before,name,origin)), name
    # Explicit acceptance in the intermediate GitHub Node, no cascade.
    review=api.review(GITHUB,PROVIDER,expected=authority(candidate,GITHUB))
    api.accept(ObjectRef(**review["review"]),actor="Disposable fixture",rationale="Review exact intermediate adoption")
    available=reconcile(workspaces,routes=routes)
    assert has_rule_delta(current_row(available,"llama-dispatcher",github_id))
    for name in targets:
        assert packages(workspaces[name])==original[name], "Candidate changed a consumer"
    print("#157: actual direct AIW/AIW Linux and indirect Llama Dispatcher candidates, no premature cascade",flush=True)

    specs={"llama-dispatcher":("LD-DOWNLOAD","src/Download_wikitext.py","Dataset download operator progress"),
           "ai-workstation":("AIW-WSL-IMPORT","bootstrap/windows/Observe-WslImport.ps1","WSL import heartbeat"),
           SUPPLEMENT["id"]:("AIWL-OPEN-WEBUI","bin/aiw-open-webui.py","Open WebUI progress contract")}
    planned={}
    grouped={}
    options={"actor":"Disposable fixture reviewer","rationale":"Explicit bounded #157 review"}
    for name,(provider_id,_) in targets.items():
        w=workspaces[name]
        identity,path,title=specs[name]
        track=register(w,origin,identity,path,title)
        assert track["tracks"][0]["status"]=="endpoint-absent"
        if name=="llama-dispatcher":
            register(w,origin,"LD-LICENSE","LICENSE","License applicability boundary")
        ledger=findings.refresh(workspaces,name,expected=None,routes=routes)
        row=next(r for r in ledger["current"] if r["provider_id"]==provider_id and r["consumer"]["path"]==".")
        assert row["state"]=="review-required" and row["finding_id"]
        planned[name]=findings.decide(workspaces,name,row["finding_id"],
            expected=ObjectRef(**ledger["ledger_revision"]),observation=row["observation"],
            disposition="plan-review",actor="Disposable fixture",rationale="Review adoption and artifact compliance separately",
            group="CCW-018-"+name,routes=routes)
        links=[{"kind":"import","id":row["finding_id"]},{"kind":"artifact","id":identity}]
        if name=="llama-dispatcher":
            links.append({"kind":"artifact","id":"LD-LICENSE"})
        spec={"id":"CCW-018-"+name,"owner":".","title":title,"goal":"Review exact adoption and bounded implementation",
              "criteria":["Exact relevant import adopted","Selected artifact assessment supported by evidence"],
              "priority":20,"paths":["."],"prerequisites":[],"links":links}
        grouped[name]=work.apply(w,{"op":"create","spec":spec},expected=None,**options)
        proof=[{"path":path,"revision":asdict(ObjectRef.of((w.repo/path).read_bytes()))}]
        try:
            work_closure.close(workspaces,name,spec["id"],expected=ObjectRef(**grouped[name]["ledger_revision"]),
                               criteria=["met","met"],evidence=proof,routes=routes,**options)
        except TypedNodeError:
            assert work.observe(w)==grouped[name]
        else:
            raise AssertionError("Unadopted or unassessed group was closed")
    candidate_repo=export_fixture(root,candidate)
    for name,(provider_id,path) in targets.items():
        w=workspaces[name]
        durable_scope=name==SUPPLEMENT["id"]
        if durable_scope:
            checkpoint(w)
        cmd=DomainCommands(w,project_owned=durable_scope)
        review=cmd.review_external(".",provider_id,candidate_repo/path,expected=authority(w,"."))
        assert review["status"]=="reviewed-not-accepted"
        assert packages(w)==original[name]
        cmd.accept(ObjectRef(**review["review"]),actor="Disposable fixture",rationale="Exact local candidate review; no upstream publication")
        assert any(r.id==RULE for r in w.build()[w.repo].inherited_rules),name
        assert all(r["status"]=="not-assessed" and r["confirmed"] is None for r in tracker.observe(w)["tracks"])
        # Explicit record of the changed observed pin; prior group remains.
        after=findings.refresh(workspaces,name,expected=ObjectRef(**planned[name]["ledger_revision"]),routes=routes,write_through=durable_scope)
        history=next(r for r in after["findings"] if r["group"]=="CCW-018-"+name)
        assert history["state"]=="accepted-exact" and history["implementation"]=="not-assessed"
        # A local child must still retain its independently accepted parent.
        for rel,old in original[name].items():
            if rel!=".":
                assert packages(w)[rel]==old, "Unexpected downstream adoption"
    print("#157: exact explicit isolated adoption in three actual consumers; independent downstream pins and implementation findings retained",flush=True)

    ld=workspaces["llama-dispatcher"]
    code=(ld.repo/"src/Download_wikitext.py").read_bytes()
    assert b"urllib.request.urlretrieve(url, zip_path)" in code
    assess(ld,"LD-DOWNLOAD","needs-change",
           "Exact script announces download but blocks in urlretrieve without a progress hook; review the two-second feedback contract.",
           "src/Download_wikitext.py")
    assess(ld,"LD-LICENSE","inapplicable",
           "License is static legal text, not a user-facing long-running operation.","LICENSE")
    win=workspaces["ai-workstation"]
    path="bootstrap/windows/Observe-WslImport.ps1"
    assert b"$HeartbeatSeconds = 15" in (win.repo/path).read_bytes()
    installer=(win.repo/"bootstrap/windows/Install-AiWorkstation.ps1").read_bytes()
    call=next(line for line in installer.splitlines() if b"Invoke-AiwObservedWslImport -Executable" in line)
    assert b"-HeartbeatSeconds" not in call
    assess(win,"AIW-WSL-IMPORT","needs-change",
           "Existing start and heartbeat feedback, but default interval is 15 seconds and actual installer call does not override it. Review first heartbeat against CCW-018.",
           path)
    linux=workspaces[SUPPLEMENT["id"]]
    test_path="tests/smoke/open-webui-contract.py"
    scope=SUPPLEMENT["id"]
    group_id="CCW-018-"+scope
    task_id="CCW018-LINUX-REVIEW"
    # Linux acceptance and finding refresh already persisted; subsequent
    # operational writes must survive Git restore without a final manual save.
    continuation=task_brief.brief(workspaces,scope,group_id,inputs=["bin/aiw-open-webui.py",test_path],routes=routes)
    assert continuation["ready_for_preparation"],continuation["current_imports"]
    prepared=tasks.prepare(workspaces,scope,task_id,group_id,inputs=["bin/aiw-open-webui.py",test_path],
                           expected=None,expected_brief=continuation["revision"],routes=routes,write_through=True,**options)
    # Existing real tests only exercise the progress helper and exception
    # termination. No Podman/systemd/browser/network operations are invoked.
    command=[sys.executable,str(linux.repo/test_path),
             "Contract.test_progress_immediate_and_periodic_then_stops",
             "Contract.test_progress_stops_on_error"]
    env={k:v for k,v in os.environ.items() if k not in ("PYTHONPATH","PYTHONHOME")}
    env["PYTHONDONTWRITEBYTECODE"]="1"
    result=subprocess.run(command,cwd=linux.repo,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=30,check=False)
    assert result.returncode==0,result.stdout.decode("utf-8",errors="replace")
    evidence="review-evidence/ccw018-open-webui.txt"
    proof=linux.repo/evidence
    proof.parent.mkdir()
    proof.write_bytes(("Exact #17 commit: "+SUPPLEMENT["commit"]+"\n"
        "Tests: Contract.test_progress_immediate_and_periodic_then_stops, Contract.test_progress_stops_on_error\n"
        "Test source SHA-256: "+ObjectRef.of((linux.repo/test_path).read_bytes()).sha256+"\n"
        "Exit code: 0\n").encode()+result.stdout)
    approved=assess(linux,"AIWL-OPEN-WEBUI","compliant",
        "Scoped to existing progress helper: actual pinned tests prove immediate message, heartbeat after two seconds and termination on success/error. No live service or full operation claim.",evidence,write_through=True)
    # Independent artifact edits invalidate compliance, not the accepted rule.
    code_path=linux.repo/"bin/aiw-open-webui.py"
    exact=code_path.read_bytes()
    code_path.write_bytes(exact+b"\n# disposable revision invalidation probe\n")
    changed=tracker.observe(linux)["tracks"][0]
    assert changed["status"]=="review-required" and changed["dependent_changed"] and not changed["source_changed"]
    code_path.write_bytes(exact)
    assert tracker.observe(linux)==approved
    print("#157: actual Linux #17 progress tests pass; bounded compliant/inapplicable dispositions, Windows and Dispatcher needs-change remain open",flush=True)
    # The optional attempt records an inspection, not fabricated code changes.
    draft=tasks.result_draft(workspaces,scope,task_id,summary="Existing exact helper passed two actual pinned tests; no code changes",
                             evidence_paths=[evidence],unresolved_questions=[],routes=routes)
    assert not draft["changed_files"]
    submitted=tasks.submit(workspaces,scope,task_id,draft,expected=ObjectRef(**prepared["ledger_revision"]),
                           routes=routes,write_through=True,**options)
    reviewed=tasks.review(workspaces,scope,task_id,expected=ObjectRef(**submitted["ledger_revision"]),
                          disposition="accepted",criteria=["met","met"],routes=routes,write_through=True,**options)
    review_id=reviewed["tasks"][0]["record"]["reviews"][-1]["id"]
    # Explicit closure does not mutate the source provider or other groups.
    closed=work_closure.close(workspaces,scope,group_id,expected=ObjectRef(**grouped[scope]["ledger_revision"]),
                              criteria=["met","met"],evidence=[],task={"id":task_id,"review":review_id},
                              routes=routes,write_through=True,**options)
    assert closed["issues"][0]["status"]=="closed"
    for name in ("llama-dispatcher","ai-workstation"):
        w=workspaces[name]
        _,path,_=specs[name]
        try:
            work_closure.close(workspaces,name,"CCW-018-"+name,expected=ObjectRef(**grouped[name]["ledger_revision"]),
                criteria=["met","met"],evidence=[{"path":path,"revision":asdict(ObjectRef.of((w.repo/path).read_bytes()))}],
                routes=routes,**options)
        except TypedNodeError:
            assert work.observe(w)==grouped[name] and grouped[name]["issues"][0]["status"]=="open"
        else:
            raise AssertionError("Needs-change group incorrectly closed")
    lesson=knowledge_records.apply(linux,{"op":"lesson-create","id":"CCW018-LESSON","owner":".",
        "title":"Independent operator progress evidence","lesson":"Existing progress implementation may be verified without new code; inspect the exact source and test results.",
        "basis":[{"kind":"task-review","id":task_id,"revision":review_id}],"proposed_rule":None},
        expected=None,write_through=True,**options)
    assert lesson["lessons"][0]["promotion"] is None
    print("#157 I5: actual Linux bounded group prepared, tested, reviewed, explicitly closed and learned; Windows and Dispatcher remain open",flush=True)

    # Both operational ledgers, exact evidence and accepted Context must
    # survive independent Git restoration, with no candidate transport needed.
    recorded=work_status.record(workspaces,SUPPLEMENT["id"],
        expected_imports=ObjectRef(**findings.status(linux,reconcile(workspaces,routes=routes),SUPPLEMENT["id"])["ledger_revision"]),
        expected_artifacts=ObjectRef(**approved["ledger_revision"]),routes=routes,write_through=True)
    assert recorded["artifacts"]["tracks"][0]["status"]=="compliant"
    # No final manual checkpoint: each operation already persisted its own
    # exact owner-local records. Only the fixture owns the Git commit.
    git(linux.repo,"-c","core.autocrlf=false","add","-f",DIRECTORY)
    revision=commit(linux.repo,"Disposable verified artifact and accepted Context checkpoint")
    clone=root/"restored-linux"
    checkout_raw(linux.repo,clone,revision)
    git(clone,"remote","remove","origin")
    restored=restore_checkpoint(clone,root/"restored-runtime")
    reopened=TypedWorkspace(clone,Path(restored["control"]),LocalObjectStore(Path(restored["store"])),node_paths=restored["node_paths"])
    assert packages(reopened)==packages(linux)
    assert tracker.observe(reopened)==tracker.observe(linux)
    assert (reopened.control/findings.FILE).read_bytes()==(linux.control/findings.FILE).read_bytes()
    assert reopened.store.read(ObjectRef.of(proof.read_bytes()))==proof.read_bytes()
    assert work.observe(reopened)==closed
    assert tasks.observe(reopened)==reviewed
    assert knowledge_records.observe(reopened)==lesson
    assert "closed" in work.render(work.observe(reopened),"state")
    assert not git(clone,"status","--porcelain","--untracked-files=all")
    # Restore the remaining explicitly configured processing roots into
    # independent clones too. The unpublished candidate exists only in the
    # disposable local fixture; no network or live publication is involved.
    offline = {scope: reopened}
    for i, (name, workspace) in enumerate(sorted(workspaces.items())):
        if name == scope:
            continue
        checkpoint(workspace)
        git(workspace.repo, "-c", "core.autocrlf=false", "add", "-f", DIRECTORY)
        exact_commit = commit(workspace.repo, "Disposable processing checkpoint")
        destination = root / ("o" + str(i))
        checkout_raw(workspace.repo, destination, exact_commit)
        git(destination, "remote", "remove", "origin")
        result = restore_checkpoint(destination, root / ("t" + str(i)))
        offline[name] = TypedWorkspace(destination, Path(result["control"]),
                                         LocalObjectStore(Path(result["store"])),
                                         node_paths=result["node_paths"])
        assert packages(offline[name]) == packages(workspace)
    live_observation = reconcile(workspaces, routes=routes)
    assert reconcile(offline, routes=routes) == live_observation
    # No original runtime/checkout can be consulted by the next cycle.
    for name, workspace in workspaces.items():
        workspace.repo.parent.rename(root / ("retired-" + name))

    # Explicitly selected consumer owners, no writes to the candidate.
    candidate_control = {p.name: p.read_bytes()
                         for p in offline["operator-progress-candidate"].control.iterdir()}
    cycle = work_status.record_many(offline, sorted(targets), routes=routes, write_through=True)
    assert cycle == work_status.record_many(offline, list(reversed(sorted(targets))),
                                            routes=routes, write_through=True)
    assert candidate_control == {p.name: p.read_bytes()
                                 for p in offline["operator-progress-candidate"].control.iterdir()}
    assert work.observe(reopened) == closed
    assert work.observe(offline["llama-dispatcher"]) == grouped["llama-dispatcher"]
    assert work.observe(offline["ai-workstation"]) == grouped["ai-workstation"]
    assert cycle["owners"][scope]["artifacts"]["tracks"][0]["status"] == "compliant"
    assert any(t["status"] == "needs-change" for t in cycle["owners"]["llama-dispatcher"]["artifacts"]["tracks"])
    assert any(t["status"] == "needs-change" for t in cycle["owners"]["ai-workstation"]["artifacts"]["tracks"])

    # Reuse the explicit processing configuration for a fresh CLI handoff,
    # independently of GUI selection and with no new native record writes.
    import contextlib
    import io
    from contextcanon.cli import main as cli
    from contextcanon.graph_cli import MANIFEST_SCHEMA
    from contextcanon.processing_config import SCHEMA as PROCESSING_SCHEMA
    manifest = root / "offline-manifest.json"
    manifest.write_text(json.dumps({"schema": MANIFEST_SCHEMA, "unavailable": [],
        "workspaces": [{"scope": name, "repo": str(w.repo), "control": str(w.control),
                        "store": str(w.store.root), "node_paths": list(w.paths)}
                       for name, w in sorted(offline.items())]}), encoding="utf-8")
    route_file = root / "offline-routes.json"
    route_file.write_text(json.dumps([asdict(route) for route in routes]), encoding="utf-8")
    config = root / "offline-processing.json"
    config.write_text(json.dumps({"schema": PROCESSING_SCHEMA, "manifest": manifest.name,
                                  "routes": route_file.name}), encoding="utf-8")
    before_controls = {name: {p.name: p.read_bytes() for p in w.control.iterdir()}
                       for name, w in offline.items()}
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        status = cli(["work", "--processing-config", str(config), "--scope", scope,
                      "brief", group_id, "--input", "bin/aiw-open-webui.py", "--input", test_path])
    assert status == 0, stderr.getvalue()
    fresh = task_brief.brief(offline, scope, group_id, inputs=["bin/aiw-open-webui.py", test_path], routes=routes)
    assert json.loads(stdout.getvalue()) == fresh
    assert fresh["issue"]["status"] == "closed" and not fresh["ready_for_preparation"]
    assert fresh["artifacts"][0]["status"] == "compliant"
    # External code change must invalidate implementation independently of
    # the retained accepted Context and the already-reviewed closed Issue.
    dependent = reopened.repo / "bin/aiw-open-webui.py"
    exact = dependent.read_bytes()
    baseline = packages(reopened)
    dependent.write_bytes(exact + b"\n# disposable offline invalidation probe\n")
    assert local_invalidation.observe(reopened)["missing_artifact_observations"] == ["AIWL-OPEN-WEBUI"]
    changed = task_brief.brief(offline, scope, group_id, inputs=["bin/aiw-open-webui.py", test_path], routes=routes)
    assert changed["artifacts"][0]["status"] == "review-required"
    assert changed["context"] == fresh["context"] and packages(reopened) == baseline
    assert changed["issue"]["status"] == "closed"  # no inferred lifecycle mutation
    dependent.write_bytes(exact)
    assert fresh == task_brief.brief(offline, scope, group_id, inputs=["bin/aiw-open-webui.py", test_path], routes=routes)
    assert before_controls == {name: {p.name: p.read_bytes() for p in w.control.iterdir()}
                               for name, w in offline.items()}
    # The same routes with an unavailable candidate are explicitly incomplete.
    from contextcanon.dependency_core import Coverage, Availability
    unavailable = [Coverage("operator-progress-candidate", Availability.UNAVAILABLE,
                            reason="Disposable offline provider unavailable")]
    limited = {name: w for name, w in offline.items() if name != "operator-progress-candidate"}
    missing = work_status.check_many(limited, unavailable=unavailable, routes=routes)
    assert not missing["ok"] and not missing["owners"]["operator-progress-candidate"]["coverage_complete"]
    assert before_controls == {name: {p.name: p.read_bytes() for p in w.control.iterdir()}
                               for name, w in offline.items()}
    for source,case in inputs.values():
        verify(source,case["commit"])
    print("#157: fresh offline Git restoration of all configured roots, idempotent explicit multi-owner cycle, configured handoff, independent artifact invalidation, unavailable provider and unchanged frozen inputs",flush=True)


def main():
    corpus=Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory(prefix="mvr-work-") as temp:
        prove(corpus,Path(temp).resolve())


if __name__=="__main__":
    main()
