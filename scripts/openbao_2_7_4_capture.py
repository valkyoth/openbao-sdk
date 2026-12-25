#!/usr/bin/python3 -EsSB
"""Capture the signed 2.7.4 server contract without changing released profile inputs."""

import argparse
import signal

import openbao_maintenance_capture as maintenance

VERSION = "2.7.4"
IMAGE = (
    "sha256:6e7c059d654591ae0bc342e9d86d7f8e8c63ecc3353d1b7ea9087da302969908",
    "sha256:e4041d79e8d97bb94101afcaf3aee114717f4173ca2c68576ef6c815aaa5475f",
)


def run(image_only=False):
    # Scope the extra pins to this capture. Older reports bind the original
    # maintenance runner and must not gain a dependency on the new patch.
    inputs = maintenance.tls.INPUTS
    maintenance.require(VERSION not in maintenance.PINS)
    maintenance.PINS[VERSION] = IMAGE
    try:
        maintenance.tls.INPUTS = (*inputs, "scripts/openbao_2_7_4_capture.py")
        if image_only:
            maintenance.verify_signature(VERSION)
            print("OpenBao 2.7.4 signed image and Linux amd64 manifest verified")
        else:
            maintenance.capture(VERSION)
    finally:
        maintenance.tls.INPUTS = inputs
        del maintenance.PINS[VERSION]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--verify-image-only", action="store_true")
    args = parser.parse_args()
    for number in (signal.SIGINT, signal.SIGTERM):
        signal.signal(number, maintenance.harness.interrupted)
    try:
        run(args.verify_image_only)
    except (maintenance.harness.HarnessError, maintenance.base.SnapshotError,
            OSError, ValueError, KeyError, TypeError):
        raise SystemExit("2.7.4 capture failed; no compatibility promotion") from None
