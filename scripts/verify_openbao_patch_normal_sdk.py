#!/usr/bin/python3 -EsSB
"""Require exact current normal-build SDK evidence, including the packaged README."""

import argparse
from pathlib import Path

import openbao_2_6_5_sdk as legacy
import openbao_2_7_1_sdk_advanced as patch_271
import openbao_2_7_2_sdk_advanced as modern
import verify_openbao_2_6_5_sdk as legacy_evidence

base, harness = legacy.base, legacy.harness
FIXTURES = {"2.6.5": legacy, "2.7.1": patch_271, "2.7.2": modern}
# Report and sealed executable identities, independently retained for each patch.
PINS = {
    "2.7.1": ("3d49edb73993b37e0bfb7641907ac8c755671f30a418e5fd30456288814ead42",
              "5622dacdc5ccbf9bf0fe77951d79d3327e4335bef532c65b15b08e75f663df7c"),
    "2.6.5": ("4b088afeca8827e28fdd55c4a78adc3a4ec9478dd5411e3999dc89ee1c4e1a4a",
              "66b74763d90c449f9be30ade3039ae19db60b446c2eecaeca57744149d18794e"),
    "2.7.2": ("5c9badcd5d7b394e60df171ec1f22ab4b0c3371239cc74e99440612b9abaf421",
              "d38f5e83bf488c29c45d96776c837d8321f621ef9417907025668225bfb4f870"),
}


def output(version):
    name = {"2.6.5": "sdk-normal-tls-v7.json", "2.7.1": "sdk-advanced-normal-tls-v4.json",
            "2.7.2": "sdk-advanced-normal-tls-v8.json"}[version]
    return legacy.patch.ROOT / "compat/onboarding" / version / name


def expected(version, binary_digest):
    fixture = FIXTURES[version]
    common = {**fixture.execution.EXECUTION_ASSURANCE, **fixture.normal_sdk.verify(),
              "version": version, "inputs": fixture.input_hashes(normal=True),
              "test_binary_sha256": binary_digest, "features": fixture.FEATURES,
              "image_linux_amd64_digest": fixture.patch.AMD64,
              "image_index_digest": fixture.patch.INDEX, "outcome": "passed"}
    if version == "2.6.5":
        return {**common, "schema": "openbao-patch-sdk-tls/v1", "test": fixture.TEST,
                "checks": legacy_evidence.CHECKS}
    return {**common, "schema": "openbao-patch-sdk-advanced-tls/v1", "tests": fixture.TESTS,
            "checks": fixture.CHECKS, "backup_decryption_verified": False,
            "synthetic_indices": "test-only-never-observable-cancellation-and-timeout"}


def validate(version, data):
    legacy.patch.require(version in FIXTURES and version in PINS)
    pin = PINS[version]
    legacy.patch.require(pin is not None)
    report_digest, binary_digest = pin
    legacy.patch.require(base.sha256(data) == report_digest)
    report = base.parse_json(data, 128 * 1024)
    required = expected(version, binary_digest)
    legacy.patch.require(data == base.canonical_json(report)
                         and data == base.canonical_json(required))
    return report


def verify(version):
    return validate(version, base.read_regular_file(output(version), 128 * 1024))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", choices=FIXTURES)
    parser.add_argument("--retain", type=Path)
    args = parser.parse_args()
    if args.retain and not args.version:
        parser.error("--retain requires --version")
    try:
        if args.retain:
            data = base.read_regular_file(args.retain, 128 * 1024)
            validate(args.version, data)
            base.write_immutable(output(args.version), data)
        for version in ([args.version] if args.version else FIXTURES):
            verify(version)
    except (harness.HarnessError, base.SnapshotError, legacy.candidate.registry.RegistryError,
            OSError, ValueError, KeyError, TypeError):
        print("Final normal-build SDK evidence missing or invalid; release gate blocked")
        return 1
    print("Normal-build SDK TLS evidence verified; every input including README matches exactly; release approval remains separate")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
