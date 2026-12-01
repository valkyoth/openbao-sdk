#!/usr/bin/python3 -EsSB
"""Retain exact 2.7.2 advanced normal and candidate SDK evidence separately."""

import argparse
from pathlib import Path

import openbao_2_7_2_sdk_advanced as fixture
import verify_openbao_2_7_2 as initial

PINS = {
    "normal": ("3a59b423bcc3247b84035af403b1588b2bf4b2f0bccc04ae47aa5b75a26cb306",
               "f8265aa0e836ba5a31acc7d31c9837ec4ec323641277693cb5586fde9e05f19c"),
    "candidate": ("1f154e0ab789223ad95d1a7bc22d8acb9eaa74e4ad75c4431e35c388abb0172c",
                  "45646e21ec88c94e191cbbef75887b3e62332a5dbe35e9ae645d5a3d150225d5"),
}


def output(mode):
    fixture.patch.require(mode in PINS)
    return initial.OUTPUT / (f"sdk-advanced-{mode}-tls-v8.json")


def expected(mode, binary):
    normal = mode == "normal"
    report = {
        **fixture.execution.EXECUTION_ASSURANCE,
        "schema": "openbao-patch-sdk-advanced-tls/v1",
        "version": fixture.patch.VERSION,
        "inputs": fixture.input_hashes(normal=normal),
        "test_binary_sha256": binary,
        "tests": fixture.TESTS,
        "features": fixture.FEATURES,
        "checks": fixture.CHECKS,
        "scope": "public-sdk-strict-disposable-candidate-build",
        "image_linux_amd64_digest": fixture.patch.AMD64,
        "image_index_digest": fixture.patch.INDEX,
        "routable": False,
        "outcome": "passed",
        "backup_decryption_verified": False,
        "synthetic_indices": "test-only-never-observable-cancellation-and-timeout",
    }
    if normal:
        report.update(fixture.normal_sdk.verify())
    else:
        generated = fixture.base.sha256(fixture.candidate.registry.rust_output(
            fixture.candidate.verify(), verification_candidate=True))
        report.update(
            candidate_registry_sha256=fixture.candidate.EXPECTED_SHA256,
            candidate_generated_rust_sha256=generated,
            source_scope="repository-inputs-with-explicit-generated-candidate-override",
        )
    return report


def validate(mode, data):
    digest, binary = PINS[mode]
    report = initial.checked(data, digest, 128 * 1024)
    fixture.patch.require(data == fixture.base.canonical_json(report)
                          and report == expected(mode, binary))
    return report


def verify(mode):
    return validate(mode, fixture.base.read_regular_file(output(mode), 128 * 1024))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=PINS)
    parser.add_argument("--retain", type=Path)
    args = parser.parse_args()
    if args.retain and not args.mode:
        parser.error("--retain requires --mode")
    try:
        if args.retain:
            data = fixture.base.read_regular_file(args.retain, 128 * 1024)
            validate(args.mode, data)
            fixture.base.write_immutable(output(args.mode), data)
        for mode in ([args.mode] if args.mode else PINS):
            verify(mode)
    except (fixture.harness.HarnessError, fixture.base.SnapshotError,
            fixture.candidate.registry.RegistryError, OSError, ValueError, KeyError, TypeError):
        print("2.7.2 advanced SDK evidence failed verification; no compatibility promotion")
        return 1
    print("2.7.2 advanced normal and candidate SDK evidence verified with separate scopes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
