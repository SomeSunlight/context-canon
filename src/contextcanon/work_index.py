"""Bounded scoped Issue/Decision lookup shared by GUI and CLI.

Local aliases and external numbers are search terms, not global identities.
No implicit provider lookup; coverage follows the explicitly selected view.
"""
from . import work_records as work
from .parser import ContextCanonError
from .dependency_core import GraphError


def index(workspaces, *, loaded, unavailable=(), owner_scope=None, owner_node=None,
          term="", kind="all", decision_state="all", offset=0, limit=100):
    unavailable={c.scope:c for c in unavailable}
    loaded=list(loaded)
    if (len(loaded)>200 or len(set(loaded))!=len(loaded) or
        not set(loaded)<=set(workspaces)|set(unavailable)):
        raise GraphError("Invalid explicit work view scope")
    if (owner_scope is None)!=(owner_node is None):
        raise GraphError("Current work scope requires both owner scope and Node")
    if owner_scope is not None and (owner_scope not in loaded or owner_scope not in workspaces
                                    or owner_node not in workspaces[owner_scope].paths):
        raise GraphError("Current Context outside selected work view")
    if kind not in ("all","issue","decision") or decision_state not in ("all","pending","answered","applied"):
        raise GraphError("Invalid work index filters")
    if not isinstance(term,str) or len(term)>1000 or not 0<=offset<=1_000_000 or not 1<=limit<=250:
        raise GraphError("Invalid work index search/page")
    rows,coverage=[],[]
    for scope in sorted(loaded):
        if owner_scope is not None and scope!=owner_scope:
            continue
        if scope not in workspaces:
            c=unavailable[scope]
            coverage.append({"scope":scope,"availability":c.availability.value,"reason":c.reason,"revision":None})
            continue
        try:
            v=work.observe(workspaces[scope])
        except (ContextCanonError,OSError,ValueError) as exc:
            coverage.append({"scope":scope,"availability":"unavailable","reason":str(exc),"revision":None})
            continue
        coverage.append({"scope":scope,"availability":"known","reason":None,"revision":v["revision"]})
        if kind in ("all","issue"):
            for i in v["issues"]:
                spec=i["spec"]
                if owner_node is not None and spec["owner"]!=owner_node:
                    continue
                a=i["authority"]
                aliases=[spec["id"],spec["title"],spec["goal"],spec["owner"],scope]
                if a is not None:
                    aliases.extend(["#"+str(a["number"]),a["host"]+"/"+a["repository"]+"#"+str(a["number"])])
                if i["observation"]:
                    aliases.append(i["observation"]["title"])
                if term.casefold() not in " ".join(aliases).casefold():
                    continue
                rows.append({"scope":scope,"owner":spec["owner"],"kind":"issue","id":spec["id"],
                    "title":spec["title"],"status":i["status"] if a is None else "external",
                    "readiness":i["readiness"]["state"],"authority":a,"revision":v["ledger_revision"],
                    "provider_freshness":i["provider_freshness"]})
        if kind in ("all","decision"):
            for d in v["decisions"]:
                if owner_node is not None and d["owner"]!=owner_node:
                    continue
                if decision_state!="all" and d["state"]!=decision_state:
                    continue
                if term.casefold() not in " ".join([d["id"],d["question"],d["owner"],scope,*d["issues"]]).casefold():
                    continue
                rows.append({"scope":scope,"owner":d["owner"],"kind":"decision","id":d["id"],
                             "title":d["question"],"status":d["state"],"readiness":None,
                             "authority":None,"revision":v["ledger_revision"],"provider_freshness":None})
    rows.sort(key=lambda r:(r["scope"],r["owner"],r["kind"],r["id"]))
    body={"schema":"contextcanon/work-index/v1","coverage":coverage,
          "complete":all(c["availability"]=="known" for c in coverage),
          "scope":{"loaded":sorted(loaded),"owner_scope":owner_scope,"owner_node":owner_node},
          "filters":{"text":term,"kind":kind,"decision_state":decision_state},
          "page":{"offset":offset,"limit":limit,"count":len(rows),"has_more":offset+limit<len(rows)},
          "rows":rows[offset:offset+limit]}
    return {**body,"revision":work.digest(body)}
