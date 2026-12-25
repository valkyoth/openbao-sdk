#!/usr/bin/python3 -EsSB
"""Verify retained local evidence from the supplemental current-profile CI runner."""

import openbao_current_ci as fixture

ROOT = fixture.ROOT / "compat/ci/2.3.1"
BINARY_SHA256 = "4886867ed4ff3f0bec8a372c6885401a5580465702075426429b7728345bd45f"
PINS = {
    "2.7.4": "9796b7b177c7613d8558e56bf17501ac766c255bbf07c13470d00a889a2fadff",
    "2.6.6": "ea3409840a0cb5e843b4a5a76678492eb8c13f3af94d21a1e284d08898cb0250",
    "2.7.3": "1c6d179be4238417dcbbde7895bc2236afbd2e4f511d55a0caca7f06fece8e6e",
    "2.6.4": "5890e63483cb8a392b9b22d0132cf3f21973b0f0b8bc860ee17f58a5d308c683",
    "2.6.5": "292663082a2283a685a54c1534b3a407d5d9507bf5b26f479e68e31abb4ed73d",
    "2.7.0": "c3b092b8a85a09264494179aabf4015dce7fe3e79c4e99e2dc4f9bb3f1a5ecf4",
    "2.7.1": "77d7898e5ab371633e1ffaab5aa4038754d8d7b9d9afc2d6b4fa0c150177768b",
    "2.7.2": "d14fa84b55354dab3a1ef8c4bfc2b0715f6c45622a7aada90b07c98fc90db0db",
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
