"""Read-only local invalidation derived from exact compiled/recorded inputs.

Stored import observations deliberately omit personal scope labels and route
locators. A local candidate match therefore never proves the configured
processing route is fresh. Do not recreate provenance or write any ledger.
"""
from dataclasses import asdict

from . import artifact_tracker, import_findings
from .package import compiled_package
from .reconciliation import _digest, _local_target
from .snapshot_packages import PackageBinding
from .typed_acceptance import _fingerprint
from .typed_nodes import TypedNodeError


def derive(w, compiled, revisions, imports, artifact_raw, artifacts):
    """Caller holds the workspace lock; use the already compiled authority."""
    observed = _fingerprint(w, compiled, revisions)
    recorded = imports["observed"]
    rows, used = [], set()
    for root, node in sorted(compiled.items()):
        path = root.relative_to(w.repo).as_posix()
        deps = [(ref, package, "parent") for ref, package in
                zip(node.parsed.parents, node.parent_packages)]
        deps += [(ref, package, ref.relationship) for ref, package in
                 zip(node.parsed.sources, node.source_packages)]
        for ref, accepted, relationship in deps:
            consumer = {"path": path, "node_id": node.metadata.id, **observed[path]}
            key = import_findings._key({"consumer": consumer, "provider_id": ref.id,
                                        "relationship": relationship})
            used.add(key)
            prior = recorded.get(key)
            binding = asdict(PackageBinding.of(accepted))
            reasons = []
            if prior is None:
                reasons.append("observation-not-recorded")
            elif prior["consumer"] != consumer or prior["accepted"] != binding:
                reasons.append("consumer-or-accepted-revision-changed")
            if prior is not None and prior["candidate"] is None:
                reasons.append("recorded-candidate-unknown")
            candidate = _local_target(node, ref, compiled)
            if candidate is None or compiled[candidate].metadata.id != ref.id:
                reasons.append("candidate-outside-local-observation")
            elif prior is not None and prior["candidate"] is not None:
                candidate_path = candidate.relative_to(w.repo).as_posix()
                if prior["candidate"] != observed[candidate_path]:
                    # The old ledger does not bind where the candidate was
                    # obtained. A difference is an invalidation hint, not a
                    # new finding or a change of configured monitor route.
                    reasons.append("local-candidate-differs-from-recorded")
            rows.append({"consumer": path, "provider_id": ref.id, "relationship": relationship,
                         "status": "refresh-required" if reasons else "local-inputs-match-recorded",
                         "reasons": reasons})
    for key in sorted(recorded.keys() - used):
        row = recorded[key]
        rows.append({"consumer": row["consumer"]["path"], "provider_id": row["provider_id"],
                     "relationship": row["relationship"], "status": "refresh-required",
                     "reasons": ["recorded-relationship-no-longer-observed"]})
    rows.sort(key=lambda row: (row["consumer"], row["provider_id"], row["relationship"]))
    vectors = {key: artifact_tracker._observed(w, compiled, item["spec"])
               for key, item in artifacts["tracks"].items()}
    tracks = artifact_tracker._view(artifact_raw, artifacts, vectors)["tracks"]
    missing = sorted(row["spec"]["id"] for row in tracks
                     if not row["persisted"] and all(v["state"] != "unknown" for v in row["current"].values()))
    unknown = sorted(row["spec"]["id"] for row in tracks if row["status"] == "unknown")
    result = {"schema": "contextcanon/local-invalidation/v1",
              "coverage": "authorized-local-inputs-only", "route_freshness": "not-checked",
              "authority_observation": _digest(observed), "imports": rows,
              "artifacts": [{"id": row["spec"]["id"], "finding": row["finding"],
                             "status": row["status"], "persisted": row["persisted"]} for row in tracks],
              "missing_artifact_observations": missing, "unknown_artifacts": unknown,
              "refresh_required": bool(missing or unknown or any(row["reasons"] for row in rows))}
    return {**result, "revision": _digest(result)}


def observe(w):
    """Fresh local invalidation, independent of GUI selection and route config."""
    from .durable_workspace import _observe_locked
    with w._locked():
        observed, result = _observe_locked(w, include_invalidation=True)
        if _observe_locked(w, include_invalidation=True) != (observed, result):
            raise TypedNodeError("Local inputs changed during invalidation; refresh explicitly")
        return result


def render(result):
    count = sum(bool(row["reasons"]) for row in result["imports"])
    return ("Local reconciliation: " + str(count) + " import observation(s) need refresh, "
            + str(len(result["missing_artifact_observations"])) + " unrecorded artifact vector(s), "
            + str(len(result["unknown_artifacts"])) + " unknown artifact(s). "
            "Configured routes not checked; use the explicit processing cycle for full coverage.")
