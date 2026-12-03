#!/usr/bin/env python3
"""Check an exported n8n workflow for structural consistency.

Run from any working directory:
    python3 n8n/validate_workflow.py
or:
    python3 n8n/validate_workflow.py path/to/workflow.json

This checks the export structure only. It does not prove that credentials,
external services, or a live n8n deployment are configured correctly.
"""
import argparse
import json
import sys
from pathlib import Path


def validate_workflow(workflow_path: Path) -> int:
    try:
        with workflow_path.open(encoding="utf-8") as workflow_file:
            workflow = json.load(workflow_file)
    except FileNotFoundError:
        print(f"ERROR: workflow file not found: {workflow_path}", file=sys.stderr)
        return 2
    except json.JSONDecodeError as exc:
        print(f"ERROR: invalid JSON in {workflow_path}: {exc}", file=sys.stderr)
        return 2

    errors: list[str] = []
    warnings: list[str] = []

    for key in ("name", "nodes", "connections"):
        if key not in workflow:
            errors.append(f"Missing top-level key: {key}")

    nodes = workflow.get("nodes")
    connections = workflow.get("connections")
    if not isinstance(nodes, list):
        errors.append("Top-level 'nodes' must be a list")
        nodes = []
    if not isinstance(connections, dict):
        errors.append("Top-level 'connections' must be an object")
        connections = {}

    node_names = [node.get("name") for node in nodes if isinstance(node, dict)]
    node_ids = [node.get("id") for node in nodes if isinstance(node, dict)]

    if len(node_names) != len(set(node_names)):
        duplicates = sorted({name for name in node_names if node_names.count(name) > 1})
        errors.append(f"Duplicate node names: {duplicates}")

    if len(node_ids) != len(set(node_ids)):
        errors.append("Duplicate node ids")

    name_set = set(node_names)
    all_targets: set[str] = set()

    for source_name, kinds in connections.items():
        if source_name not in name_set:
            errors.append(f"Connection source '{source_name}' is not a real node")
        if not isinstance(kinds, dict):
            errors.append(f"Connections for '{source_name}' must be an object")
            continue
        for kind, outputs in kinds.items():
            if not isinstance(outputs, list):
                errors.append(f"Connection outputs for '{source_name}' ({kind}) must be a list")
                continue
            for output_idx, edges in enumerate(outputs):
                if not isinstance(edges, list):
                    errors.append(
                        f"Connection edges for '{source_name}' output {output_idx} ({kind}) must be a list"
                    )
                    continue
                for edge in edges:
                    target = edge.get("node") if isinstance(edge, dict) else None
                    if target not in name_set:
                        errors.append(
                            f"Connection target '{target}' (from {source_name} "
                            f"output {output_idx}, kind {kind}) is not a real node"
                        )
                    else:
                        all_targets.add(target)

    trigger_types = {"n8n-nodes-base.webhook"}
    cosmetic_types = {"n8n-nodes-base.stickyNote"}
    for node in nodes:
        if not isinstance(node, dict):
            errors.append("Every node must be an object")
            continue
        name = node.get("name", "?")
        for field in ("id", "name", "type", "typeVersion", "position", "parameters"):
            if field not in node:
                errors.append(f"Node '{name}' missing field: {field}")
        if node.get("type") in trigger_types | cosmetic_types:
            continue
        if name not in all_targets:
            errors.append(f"Orphaned node (nothing connects to it): {name}")

    placeholder_nodes = [
        node.get("name", "unnamed")
        for node in nodes
        if isinstance(node, dict)
        and ("placeholder" in str(node.get("name", "")).lower()
             or ".placeholder-" in json.dumps(node.get("parameters", {})).lower())
    ]
    if placeholder_nodes:
        warnings.append(
            f"{len(placeholder_nodes)} placeholder node(s) still need real integrations: "
            + ", ".join(placeholder_nodes)
        )

    if workflow.get("active") is False:
        warnings.append("Workflow export is inactive; activate only after credentials and endpoints are configured.")

    print(f"Workflow: {workflow.get('name', workflow_path.name)}")
    print(f"Nodes: {len(nodes)}")
    print(f"Connections (source nodes with outgoing edges): {len(connections)}")
    print(f"Active in export: {workflow.get('active', 'not specified')}")

    if warnings:
        print(f"\n{len(warnings)} WARNING(S):")
        for warning in warnings:
            print(f"  - {warning}")

    if errors:
        print(f"\n{len(errors)} ISSUE(S) FOUND:")
        for error in errors:
            print(f"  - {error}")
        return 1

    print("\nNo structural issues found.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "workflow",
        nargs="?",
        type=Path,
        default=Path(__file__).with_name("relayops-lead-qualification.json"),
        help="path to an n8n workflow export (defaults to the adjacent project export)",
    )
    args = parser.parse_args()
    return validate_workflow(args.workflow)


if __name__ == "__main__":
    raise SystemExit(main())
