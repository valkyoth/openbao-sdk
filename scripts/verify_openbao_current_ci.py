#!/usr/bin/python3 -EsSB
"""Verify retained local evidence from the supplemental current-profile CI runner."""

import openbao_current_ci as fixture

ROOT = fixture.ROOT / "compat/ci/2.3.0"
BINARY_SHA256 = "a035025d58aa5754a5252804faa757f0fbd9001ada5b2349ed233b53764abdd8"
PINS = {
    "2.6.6": "81d4aa0d4d9150f76547c990fcf306882654d5999aa1c28846ac26a3ebdc4680",
    "2.7.3": "9b11eb799b461c537165e7346bb9455973f2ecbf716167b3599b29ae528d5ea5",
    "2.6.4": "16ee35bfcdf230cb390285e226f97fdb9eca97b2a661b04589b164d42309c880",
    "2.6.5": "edf7fdc31183fd661c8874b7f3f0e5d10ae5a22bda28b09bfc00f88df43f2e23",
    "2.7.0": "59d237e9e0ef056355b45ff35f0d9cf577358121f62d86a04290eb52aaca9058",
    "2.7.1": "eb0ff82d1ccbb45ff8e659437b88ae09dfc67e0c679aeb33cb10e14009e5b263",
    "2.7.2": "799eb6e4dc2c4bb21bd5491f580ece1b05ffd8b93be275d07e467b56ff06ac8c",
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
