#!/usr/bin/python3 -EsSB
"""Verify retained local evidence from the supplemental current-profile CI runner."""

import openbao_current_ci as fixture

ROOT = fixture.ROOT / "compat/ci/2.3.0"
BINARY_SHA256 = "a035025d58aa5754a5252804faa757f0fbd9001ada5b2349ed233b53764abdd8"
PINS = {
    "2.6.6": "116fa8f5e85260b747ca4449f36fea558e9b5aef4ad0a071bcde0797c23b0160",
    "2.7.3": "aa09aca6634e1f944989567afeff2f39b45b14d6fcdfa1d8c88dc2a4d4ed5f52",
    "2.6.4": "c7352d5a80db57f62383e47c2913f8e23693b58faac69f275376bc0165fd3360",
    "2.6.5": "7177e4ac51a4471d3111267363651b415e3f2201eb5f0769d71a3022bf3f11b2",
    "2.7.0": "40f308c9b4b27f0abc611667ba93e0fc399c92455888d988f7c135008abefc2c",
    "2.7.1": "83881b76e05381131740a6e3e0dec64db3fe74fc2812aebd45de717605ff1ab3",
    "2.7.2": "65f62c60be3a8078a1a8a99477eaa9214e4ae0231a19de50b085566b9cef243e",
}


def validate(version, data):
    fixture.require(version in PINS and fixture.base.sha256(data) == PINS[version])
    report = fixture.base.parse_json(data, 128 * 1024)
    expected = {
        "schema": "openbao-current-ci/v1", "version": version, "outcome": "passed",
        "image_linux_amd64_digest": fixture.RELEASES[version].AMD64,
        "test_binary_sha256": BINARY_SHA256, "inputs": fixture.input_hashes(),
        "build_provenance": "local-trusted-builder-not-attested", "tls": "TLSv1.3",
        "executable_storage": "sealed-memfd", "cleanup": "passed",
        "scope": "eight-public-sdk-core-operations-not-full-endpoint-or-advanced-coverage",
        "attestation": {"schema": "openbao-core-flow-attestation/v1", "version": version,
                        "executed": list(fixture.OPERATIONS),
                        "skipped": list(fixture.harness.OPENBAO_2_6_OPERATION_IDS)},
    }
    fixture.require(data == fixture.base.canonical_json(report)
                    and data == fixture.base.canonical_json(expected))
    return report


def verify(version):
    return validate(version, fixture.base.read_regular_file(ROOT / f"{version}.json", 128 * 1024))


def main():
    try:
        fixture.require(set(PINS) == set(fixture.VERSIONS))
        for version in fixture.VERSIONS:
            verify(version)
    except (fixture.harness.HarnessError, fixture.base.SnapshotError, OSError, ValueError, KeyError, TypeError):
        print("Retained current-profile CI evidence missing or invalid")
        return 1
    print(f"{len(PINS)} local CI-runner TLS/SDK reports verified; GitHub execution approval remains separate")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
