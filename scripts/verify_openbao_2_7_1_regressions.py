#!/usr/bin/python3 -EsSB
"""Verify exact patch-regression artifacts and the reviewed API delta."""

import argparse
import copy
from pathlib import Path

import openbao_2_7_1_regressions as runner
import verify_openbao_2_7_1 as initial
from maintenance_control_evidence import expected_inputs

patch, base = runner.patch, runner.base
OUTPUT = initial.OUTPUT
OPENAPI_SHA256 = "7e7e778beb427a7be13576076f0a68ae1d4db19fc4bc0819df8fb0f8956d90dc"
PREVIOUS_OPENAPI_SHA256 = "5197838a955d3a7ea188c93595f44aa38999cd04a01ec1e04de1335feb1d025d"
REFRESH_OPENAPI_SHA256 = "b18aa1d63957ba2c991c7f66cb902c5307db851b5f77a17e5d6ca6535435ad46"
# The immutable candidate registry includes these historical report identities.
REPORTS = {
    "api": "2584a5833089a5b1d99b75eb94f402f8a9253572e3efb12a29514faca08cec55",
    "control-groups": "5731d362fa9a907aad5c304a6ddba0935a4cf0e0b98f5b3d478429a605674d8d",
    "external-keys": "6b7e420082add2f612178e660e751de2814404b9e15174b5144e1774a083ac4f",
    "mfa-totp": "f60afaad5b747fadd5a04635277b932f49d761317964199e3e9fbc79a5929558",
    "pki": "eeb1b4dcb157ef9d629e9dea1add18062ed061864c70e1eaec9dbf9fe05c47ee",
    "system": "7378657bfc58b3658a2831068263f078b03d90f21aeac22b3024fa7f8632c587",
    "transit": "d9995a9cbb0e869d98539ecb7656056f7610660d19e2eb4ea9b5fe7568e10e5a",
    "workflow-cas": "06bc49b04cfa991f73b027906f5cde8ff5980527165eade1c4d05b9ba09874ec",
}
CURRENT_REPORTS = {
    "api": "0982e26df14c1a784727bcd1655130371c270b753614fd8f3050a7156e19c3c0",
    "external-keys": "c20063fb1ff6613cb5f88162eb882c58b9ad9a41a3d1d6ab4037e7c30c6d9ddd",
    "transit": "8e2f48626c33507c24a47a14026eda68ba9ebaeefac4ff45e95a62ea1d68fd8c",
    "pki": "c042e8ec1dddfa0d2115c9241a92102073d0da53981d8da13f364fa366228b2c",
    "workflow-cas": "dd45cf2c6260257101ea9f0c47dd994ca536d7ad7dc2f55b47ce03f5f54b4c02",
    "control-groups": "5731d362fa9a907aad5c304a6ddba0935a4cf0e0b98f5b3d478429a605674d8d",
    "system": "72a261f85e8b30363081e967bbed6bcba6861f5f92e03d2a4e7626cee3ae72b1",
    "mfa-totp": "6bf583e03adf366b67712f9694eecc8d7a6ac74af08fc61b3098eac8b806ae49",
}
MODULES = {"external-keys": runner.external, "transit": runner.transit, "pki": runner.pki,
           "workflow-cas": runner.workflow, "control-groups": runner.control,
           "system": runner.system, "mfa-totp": runner.mfa}


def compare_api(before, after):
    """Only collapse the two reviewed equivalent LIST/SCAN projections."""
    left, right = copy.deepcopy(before["document"]), copy.deepcopy(after["document"])
    patch.require(left["info"]["version"] == "2.7.0" and right["info"]["version"] == patch.VERSION)
    patch.require(before["mounts"] == after["mounts"])
    right["info"]["version"] = left["info"]["version"]
    patch.require(left["components"] == right["components"])
    for doc in (left, right):
        for path, operation, schema in (("/sys/namespaces", "namespaces-{}-namespaces", "Namespaces{}NamespacesResponse"),
                                        ("/sys/workflows/manage", "workflows-{}-workflows-manage", "Workflows{}WorkflowsManageResponse")):
            schemas = doc["components"]["schemas"]
            patch.require(schemas[schema.format("List")] == schemas[schema.format("Scan")])
            get = doc["paths"][path]["get"]
            selected = next((kind for kind in ("list", "scan") if get["operationId"] == operation.format(kind)), None)
            patch.require(selected is not None)
            ref = get["responses"]["200"]["content"]["application/json"]["schema"]
            patch.require(ref == {"$ref": "#/components/schemas/" + schema.format(selected.title())})
            parameters = get["parameters"]
            expected = [{"in": "query", "name": kind, "required": True,
                         "schema": {"enum": ["true"], "type": "string"}} for kind in ("list", "scan")]
            patch.require(sorted(parameters, key=lambda item: item["name"]) == expected)
            get["parameters"] = expected
            get["operationId"] = operation.format("list")
            ref["$ref"] = "#/components/schemas/" + schema.format("List")
        path = "/{kv_v2_mount_path}/detailed-metadata/{path}"
        get = doc["paths"][path]["get"]
        patch.require(get["operationId"] in {
            "kv-list-detailed-metadata-path", "kv-scan-detailed-metadata-path"})
        expected = [{"in": "query", "name": kind, "required": True,
                     "schema": {"enum": ["true"], "type": "string"}}
                    for kind in ("list", "scan")]
        patch.require(sorted(get["parameters"], key=lambda item: item["name"]) == expected)
        get["operationId"] = "kv-list-detailed-metadata-path"
        get["parameters"] = expected
    patch.require(left == right)


def report_path(suite):
    patch.require(suite in REPORTS)
    suffix = "-tls-v2.json" if suite == "control-groups" else "-tls-v4.json"
    return OUTPUT / (suite + suffix)


def validate_report(suite, data):
    report = initial.checked(data, CURRENT_REPORTS[suite], 128 * 1024)
    expected = {"schema": "openbao-patch-regression/v1", "version": patch.VERSION, "suite": suite,
                "inputs": runner.input_hashes(), "image_linux_amd64_digest": patch.AMD64,
                "image_index_digest": patch.INDEX, "tls": "TLSv1.3",
                "scope": "server-fixture-only-not-sdk-integration", "routable": False, "outcome": "passed",
                "harness_checks": ["exact-version", "tls-rejections", "resource-limits", "network-isolation", "cleanup"]}
    if suite == "api":
        expected.update(checks=["full-builtin-openapi", "raw-storage-enabled", "external-plugins-absent"],
                        openapi_sha256=REFRESH_OPENAPI_SHA256)
    else:
        expected["checks"] = MODULES[suite].CHECKS
    if suite == "control-groups":
        expected["inputs"] = expected_inputs(patch.VERSION, base.sha256(data), expected["inputs"])
        expected.update(server_replay_rejected=False, outcome="completed-with-known-upstream-replay-failure")
    patch.require(base.canonical_json(report) == base.canonical_json(expected))
    return report


def validate_api(data, *, refreshed=False):
    return validate_pinned_api(data, REFRESH_OPENAPI_SHA256 if refreshed else OPENAPI_SHA256)


def validate_pinned_api(data, digest):
    api = initial.checked(data, digest, base.MAX_OPENAPI_BYTES)
    mounts = initial.verify()["initial-openapi.json"]["mounts"]
    patch.require(api == patch.normalize_api(api["document"], mounts))
    prior = patch.tls.staged.verify()
    compare_api(base.parse_json(prior["openapi.json"], base.MAX_OPENAPI_BYTES), api)
    return api


def verify():
    api = validate_api(base.read_regular_file(OUTPUT / "openapi.json", base.MAX_OPENAPI_BYTES))
    validate_pinned_api(base.read_regular_file(OUTPUT / "openapi-v3.json", base.MAX_OPENAPI_BYTES),
                        PREVIOUS_OPENAPI_SHA256)
    validate_api(base.read_regular_file(OUTPUT / "openapi-v4.json", base.MAX_OPENAPI_BYTES), refreshed=True)
    for suite in REPORTS:
        validate_report(suite, base.read_regular_file(report_path(suite), 128 * 1024))
    return api


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retain", choices=tuple(REPORTS))
    parser.add_argument("--result", type=Path)
    args = parser.parse_args()
    try:
        if args.retain:
            if not args.result:
                parser.error("--retain requires --result (API result uses its directory)")
            source = args.result / "report.json" if args.retain == "api" else args.result
            data = base.read_regular_file(source, 128 * 1024)
            validate_report(args.retain, data)
            if args.retain == "api":
                api = base.read_regular_file(args.result / "openapi.json", base.MAX_OPENAPI_BYTES)
                validate_api(api, refreshed=True)
                base.write_immutable(OUTPUT / "openapi-v4.json", api)
            base.write_immutable(report_path(args.retain), data)
        else:
            verify()
    except (runner.harness.HarnessError, base.SnapshotError, OSError, ValueError, KeyError, TypeError):
        print("2.7.1 regression evidence failed; no promotion")
        return 1
    print("2.7.1 server evidence verified; replay limitation retained; no SDK promotion")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
