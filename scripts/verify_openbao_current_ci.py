#!/usr/bin/python3 -EsSB
"""Verify retained local evidence from the supplemental current-profile CI runner."""

import openbao_current_ci as fixture

ROOT = fixture.ROOT / "compat/ci/2.2.7"
BINARY_SHA256 = "04b5e9c264182eea20e3af8333b0ae6af67859f9cd3f374b442c597aa56b6aeb"
PINS = {
    "2.6.6": "529299c4bc7868552c17416c8bbe81e6b2f0aee631fa1f616c9b90c354f049cc",
    "2.7.3": "e8d32a4531fab880b8698a880fac58a2df6eadaf3db67c8bd2f8f8f3b14b3156",
    "2.6.4": "1a8467a85799f1141026d78f89d6431071cbd2fbc53d21024fe6e0d3db2bb1f5",
    "2.6.5": "c6762d7907ca69acd0d29c7064aba1d49e024040e5b80c334b2b0622ce4ebb7e",
    "2.7.0": "41ac743ec362d3c3caaa2f240770f79237f7bdd54b4ed165b0b81b003a41a232",
    "2.7.1": "56a80e3032b5c663a8c76f119bf1c19a9d0881eec5787a1e238f1541809034b9",
    "2.7.2": "ce9f3bac5a6a8724617c1977a9d40c11390429e4d22fbbb32f2d716e7c93a93a",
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
