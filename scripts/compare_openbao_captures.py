#!/usr/bin/python3 -EsSB
"""Compare retained OpenAPI captures for review, never for evidence approval."""

import argparse
from pathlib import Path

import openbao_api_snapshots as snapshots


ALIASES = {
    "/sys/namespaces": ("namespaces-{}-namespaces", "Namespaces{}NamespacesResponse", "namespaces"),
    "/sys/workflows/manage": ("workflows-{}-workflows-manage", "Workflows{}WorkflowsManageResponse", "workflows"),
}


def review_copy(raw):
    # Parse a private copy. Keep the wrapper, version and all other fields in the comparison.
    capture = snapshots.parse_json(raw, snapshots.MAX_OPENAPI_BYTES)
    document = capture.get("document", capture)
    if not isinstance(document, dict) or not isinstance(document.get("openapi"), str):
        raise ValueError("not an OpenAPI capture")
    paths = document["paths"]
    schemas = document["components"]["schemas"]
    if not isinstance(paths, dict) or not isinstance(schemas, dict):
        raise ValueError("invalid paths or schemas")
    for path, (operation, schema, noun) in ALIASES.items():
        if path not in paths:
            continue
        get = paths[path]["get"]
        kinds = ("list", "scan")
        kind = next((k for k in kinds if get["operationId"] == operation.format(k)), None)
        params = sorted(get["parameters"], key=lambda item: item["name"])
        ref = get["responses"]["200"]["content"]["application/json"]["schema"]
        list_name, scan_name = (schema.format(k.title()) for k in kinds)
        if (kind is None or [p["name"] for p in params] != list(kinds)
                or any(p["in"] != "query" or p["required"] is not True
                       or p["schema"] != {"type": "string", "enum": ["true"]} for p in params)
                or ref != {"$ref": "#/components/schemas/" + schema.format(kind.title())}
                or not isinstance(schemas[list_name], dict)
                or snapshots.canonical_json(schemas[list_name]) != snapshots.canonical_json(schemas[scan_name])):
            raise ValueError("unreviewed LIST/SCAN projection")
        if "summary" in get:
            prefix = "List" if kind == "list" else "Scan (recursively list)"
            if get["summary"] != f"{prefix} {noun}.":
                raise ValueError("unreviewed LIST/SCAN summary")
            get["summary"] = f"List {noun}."
        get["operationId"] = operation.format("list")
        get["parameters"] = params
        ref["$ref"] = "#/components/schemas/" + list_name
    return snapshots.canonical_json(capture)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        before, after = (snapshots.read_regular_file(p, snapshots.MAX_OPENAPI_BYTES)
                         for p in (args.before, args.after))
        print("Before SHA-256:", snapshots.sha256(before))
        print("After  SHA-256:", snapshots.sha256(after))
        if review_copy(before) != review_copy(after):
            print("Differences remain after LIST/SCAN normalization.")
            return 1
    except (OSError, snapshots.SnapshotError, KeyError, TypeError, ValueError, RecursionError):
        parser.exit(2, "Cannot compare invalid or unreviewed capture. Inspect the raw files.\n")
    print("Identical bytes." if before == after else "Equivalent after JSON and LIST/SCAN normalization.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
