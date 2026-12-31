"""CLI adapter for shared revision-checked typed domain commands (isolated I2)."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
import sys

from .domain_commands import DomainCommands
from .graph_cli import load_workspaces, _mapping
from .model import TopicTarget
from .parser import ContextCanonError
from .snapshot_engine import ObjectRef
from .typed_nodes import TypedNodeError


def _expected(parser):
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--expected-size", required=True, type=int)


def add_domain_parser(sub):
    parser = sub.add_parser("typed", help="explicit isolated typed-workspace domain operations")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--scope", required=True, help="one authorized workspace scope")
    parser.add_argument("--project-owned-write-through", action="store_true",
                        help="authorize Git-visible persistence for supported typed mutations")
    commands = parser.add_subparsers(dest="typed_command", required=True)

    for name, help_text in (("prepare", "seal and validate a completed legacy Node set"),
                            ("activate", "activate typed authority only in a disposable checkout"),
                            ("rollback-activation", "restore original legacy bytes of an unedited conversion")):
        lifecycle = commands.add_parser(name, help=help_text)
        lifecycle.add_argument("--disposable", action="store_true", required=True,
                               help="confirm explicitly authorized disposable test checkout (not production migration)")

    layout = commands.add_parser("projection-layout", help="review exact generated projections of the selected Nodes")
    layout.add_argument("--to", required=True, choices=("on-demand", "compatibility"))
    layout.add_argument("--disposable", action="store_true", required=True)
    layout.add_argument("--apply-revision", help="apply the exact reviewed layout")

    retained = commands.add_parser("retained-layout", help="review compact or expanded historical packages")
    retained.add_argument("--to", required=True, choices=("compact", "expanded"))
    retained.add_argument("--disposable", action="store_true", required=True)
    retained.add_argument("--apply-revision", help="apply the exact reviewed layout")

    def node_command(name, help):
        cmd = commands.add_parser(name, help=help)
        cmd.add_argument("node", help="exact authorized repository-relative Node path")
        _expected(cmd)
        return cmd

    discovery = node_command("import-discovery", "preview explicit import of legacy discovery into typed YAML")
    discovery.add_argument("--apply-revision", help="import the exact reviewed discovery plan")
    rule = node_command("rule", "create or edit one local Rule with exact revision")
    rule.add_argument("id")
    rule.add_argument("--create", action="store_true")
    for field in ("title", "statement", "why", "group"):
        rule.add_argument("--" + field, required=True)

    topic = node_command("topic", "create or edit one local Topic with exact revision")
    topic.add_argument("id")
    topic.add_argument("--create", action="store_true")
    topic.add_argument("--title", required=True)
    topic.add_argument("--condition", required=True)
    topic.add_argument("--targets", type=Path, required=True, help="explicit JSON array of typed Topic targets")

    node_command("register-resources", "register missing local Resource identities")
    commands.add_parser("resource-status", help="find exact historical Resource relocation candidates")
    commands.add_parser("checkpoint-resources", help="seal a verified current Resource baseline")
    move = commands.add_parser("review-resource-move", help="review exact Resource relocation and all owner locator changes")
    move.add_argument("old")
    move.add_argument("new")
    _expected(move)
    move.add_argument("--historical", action="store_true", help="review an already renamed file against sealed history")
    apply_move = commands.add_parser("apply-resource-move", help="apply reviewed Resource move or reconcile reviewed external rename")
    apply_move.add_argument("--review-sha256", required=True)
    apply_move.add_argument("--review-size", required=True, type=int)
    apply_move.add_argument("--reconcile", action="store_true")
    commands.add_parser("recover-resource-move", help="resume pending Resource move")
    commands.add_parser("cancel-resource-move", help="cancel pending Resource move")
    version = node_command("version", "set explicit Node version")
    version.add_argument("version")

    exc = node_command("exception", "set an explicit local normative Rule exception")
    exc.add_argument("target_node_id")
    exc.add_argument("target_rule_id")
    exc.add_argument("--kind", choices=("override", "remove"), required=True)
    exc.add_argument("--why", required=True)
    exc.add_argument("--statement")

    clear = node_command("clear-exception", "clear one exact local Rule exception")
    clear.add_argument("target_node_id")
    clear.add_argument("target_rule_id")

    review = node_command("review", "seal local provider candidate and preview consumer effect (no acceptance)")
    review.add_argument("provider", help="exact authorized local provider Node path")
    review.add_argument("--consumer-version")

    external = node_command("review-external", "review exact external package or clean Git candidate checkout")
    external.add_argument("source_id")
    external.add_argument("candidate", type=Path)
    external.add_argument("--consumer-version")

    discovered = node_command("review-discovered", "explicitly discover and review configured Git/local source")
    discovered.add_argument("source_id")
    discovered.add_argument("--ref", help="explicit discovery ref (Git only)")
    discovered.add_argument("--consumer-version")

    group = node_command("review-group", "review compatible direct pin vector for one consumer")
    group.add_argument("--provider", action="append", default=[], help="authorized local provider Node path; repeatable")
    group.add_argument("--external", nargs=2, action="append", default=[], metavar=("SOURCE_ID", "CANDIDATE"),
                       help="exact external source and candidate directory; repeatable")
    group.add_argument("--consumer-version")

    accept = commands.add_parser("accept", help="explicitly accept one exact reviewed candidate")
    accept.add_argument("--review-sha256", required=True)
    accept.add_argument("--review-size", type=int, required=True)
    accept.add_argument("--actor", required=True)
    accept.add_argument("--rationale", required=True)

    commands.add_parser("recover", help="resume a pending acceptance with exact evidence")
    commands.add_parser("cancel", help="cancel a pending acceptance and restore known prior bytes")


def _targets(path):
    value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_mapping)
    if not isinstance(value, list):
        raise TypedNodeError("Expected JSON array of Topic targets")
    targets = []
    for item in value:
        if (not isinstance(item, dict)
                or not {"kind", "locator", "intent"} <= item.keys()
                or not item.keys() <= {"kind", "locator", "intent", "resource_id", "why"}
                or item["kind"] not in ("resource", "context-node")
                or item["intent"] not in ("required", "optional")
                or not isinstance(item["locator"], str)
                or any(item.get(k) is not None and not isinstance(item[k], str)
                       for k in ("resource_id", "why"))):
            raise TypedNodeError("Invalid typed Topic target")
        targets.append(TopicTarget(**item))
    return tuple(targets)


def handle_domain_args(args):
    try:
        print("Validating authorized typed workspace and exact operation scope...",
              file=sys.stderr, flush=True)
        workspaces, _, _ = load_workspaces(args.manifest)
        if args.scope not in workspaces:
            raise TypedNodeError("Operation scope is not an explicitly authorized loaded workspace")
        workspace = workspaces[args.scope]
        op = args.typed_command
        if args.project_owned_write_through and op not in {"import-discovery", "rule", "topic", "version", "exception", "clear-exception", "register-resources", "checkpoint-resources", "accept", "apply-resource-move", "review", "review-external", "review-discovered", "review-group", "review-resource-move"}:
            raise TypedNodeError("Write-through is not yet qualified for this typed operation")
        api = DomainCommands(workspace, project_owned=args.project_owned_write_through)
        if op == "prepare":
            receipt = workspace.prepare()
            result = {"status": "prepared", "conversion": asdict(ObjectRef.of(receipt.encode())),
                      "nodes": [asdict(entry) for entry in receipt.nodes]}
        elif op == "activate":
            workspace.activate()
            result = {"status": "activated", "nodes": list(workspace.paths)}
        elif op == "retained-layout":
            from .typed_retained_layout import retained_layout
            result = retained_layout(workspace, args.to, expected=args.apply_revision)
        elif op == "projection-layout":
            from .typed_layout import projection_layout
            result = projection_layout(workspace, args.to, expected=args.apply_revision)
        elif op == "rollback-activation":
            workspace.rollback_activation()
            result = {"status": "rolled-back", "nodes": list(workspace.paths)}
        elif op == "accept":
            result = api.accept(ObjectRef(args.review_sha256, args.review_size),
                                actor=args.actor, rationale=args.rationale)
        elif op == "resource-status":
            result = api.resource_status()
        elif op == "checkpoint-resources":
            result = api.checkpoint_resources()
        elif op == "apply-resource-move":
            result = api.apply_resource_move(ObjectRef(args.review_sha256, args.review_size),
                                             reconcile=args.reconcile)
        elif op == "recover-resource-move":
            result = api.recover_resource_move()
        elif op == "cancel-resource-move":
            result = api.recover_resource_move(cancel=True)
        elif op == "recover":
            result = api.recover()
        elif op == "cancel":
            result = api.cancel()
        else:
            expected = ObjectRef(args.expected_sha256, args.expected_size)
            if op == "import-discovery":
                result = api.import_discovery(args.node, expected=expected, revision=args.apply_revision)
            elif op == "rule":
                result = api.put_rule(args.node, expected=expected, rule_id=args.id,
                                      title=args.title, statement=args.statement,
                                      why=args.why, group=args.group, create=args.create)
            elif op == "topic":
                result = api.put_topic(args.node, expected=expected, topic_id=args.id,
                                       title=args.title, condition=args.condition,
                                       targets=_targets(args.targets), create=args.create)
            elif op == "review-resource-move":
                result = api.review_resource_move(args.old, args.new, expected=expected, historical=args.historical)
            elif op == "register-resources":
                result = api.register_resources(args.node, expected=expected)
            elif op == "version":
                result = api.set_version(args.node, expected=expected, version=args.version)
            elif op == "exception":
                result = api.set_exception(args.node, expected=expected,
                                           target_node_id=args.target_node_id,
                                           target_rule_id=args.target_rule_id, kind=args.kind,
                                           why=args.why, statement=args.statement)
            elif op == "clear-exception":
                result = api.clear_exception(args.node, expected=expected,
                                             target_node_id=args.target_node_id,
                                             target_rule_id=args.target_rule_id)
            elif op == "review":
                result = api.review(args.node, args.provider, expected=expected,
                                    consumer_version=args.consumer_version)
            elif op == "review-external":
                result = api.review_external(args.node, args.source_id, args.candidate,
                                             expected=expected, consumer_version=args.consumer_version)
            elif op == "review-discovered":
                print("Discovering candidate through configured transport; no pins will change...", file=sys.stderr, flush=True)
                result = api.review_discovered(args.node, args.source_id, expected=expected,
                                               discovery_ref=args.ref, consumer_version=args.consumer_version)
            elif op == "review-group":
                result = api.review_group(args.node, args.provider, expected=expected,
                                          consumer_version=args.consumer_version,
                                          external=tuple((identity, Path(path)) for identity, path in args.external))
            else:
                raise TypedNodeError("Unknown typed operation")
        if args.project_owned_write_through and api.last_local_invalidation is not None:
            from .local_invalidation import render
            print(render(api.last_local_invalidation), file=sys.stderr, flush=True)
        print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
        return 0
    except (OSError, ValueError, ContextCanonError) as exc:
        print(f"contextcanon typed: error: {exc}", file=sys.stderr)
        return 2
