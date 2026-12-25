#!/usr/bin/python3 -EsSB
"""Verify retained local evidence from the supplemental current-profile CI runner."""

import openbao_current_ci as fixture

ROOT = fixture.ROOT / "compat/ci/2.3.1"
BINARY_SHA256 = "326ba7d4eddf1bd086b9a085840f9e62ed2712f1348739c27b5e80d388cafd89"
PINS = {
    "2.7.4": "c959f8045f0fff3a852e0e48f0ec8df8dbc66771708e7de19982e33fe341bfcc",
    "2.6.6": "090b685a30f2da58d6c62f10d67d2289a65442f06baf5e0cca1578b41b8cf511",
    "2.7.3": "b4d99aaf7cb276b9bc502c3298b7cfc0a82b0aed473b1d37ec673e109724783a",
    "2.6.4": "48ff63fd45cb6d81fc634af22addac2906e2b1ffb4e69a5e6799dc55ff0a1b76",
    "2.6.5": "4d358b2f0970b96b1cf3dffe201da6ab3490272c07906cd8c885eb75b4049740",
    "2.7.0": "71dc731c866dca07181363ef2950d7d9012fbf18ef4adac7aaae0fc9f4e9e0ac",
    "2.7.1": "e5a8bb53b54c6b77a66cf2bf37a41f2b3b60f2390478e64b47acf9eba4518964",
    "2.7.2": "a82ac3c5b458ae36eedb875f1fd78600f6d8857b5a3ec0b287e42516bdac469d",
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
