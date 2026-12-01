"""Verify the old package delegates to one SDK without silently enabling features."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def manifest(directory):
    with (directory / "Cargo.toml").open("rb") as source:
        return tomllib.load(source)


def main(temp):
    sdk, shim = ROOT, ROOT / "crates/openbao"
    version = manifest(sdk)["package"]["version"]
    if sys.argv[1:] == ["--packaged"]:
        for name in ("openbao-sdk", "openbao"):
            stem = f"{name}-{version}"
            with tarfile.open(ROOT / "target/package" / (stem + ".crate")) as archive:
                for member in archive:
                    path = Path(member.name)
                    if path.parts[:1] != (stem,) or ".." in path.parts or not member.isfile():
                        raise ValueError("unexpected archive member")
                    archive.extract(member, temp, filter="data")
        sdk, shim = (temp / f"{name}-{version}" for name in ("openbao-sdk", "openbao"))
    elif sys.argv[1:]:
        raise SystemExit("usage: check_sdk_migration.py [--packaged]")
    current, old = manifest(sdk), manifest(shim)
    if old["package"]["version"] != version or old["package"]["rust-version"] != current["package"]["rust-version"]:
        raise ValueError("shim version or MSRV mismatch")
    features = current["features"]
    forwarded = {name: [f"openbao-sdk/{name}"] for name in features}
    forwarded["default"] = features["default"]
    dep = old["dependencies"]["openbao-sdk"]
    if old["features"] != forwarded or dep["version"] != "=" + version or dep["default-features"] is not False or dep.get("features"):
        raise ValueError("shim feature forwarding mismatch")

    with tempfile.TemporaryDirectory(prefix="openbao-consumer-") as directory:
        root = Path(directory)
        (root / "src").mkdir()
        (root / "Cargo.lock").write_bytes((ROOT / "Cargo.lock").read_bytes())
        env = {**os.environ, "CARGO_TARGET_DIR": str(ROOT / "target")}
        def check(deps, body, error=None):
            (root / "Cargo.toml").write_text(
                '[package]\nname = "sdk-consumer"\nversion = "0.0.0"\nedition = "2024"\n'
                + '[workspace]\n[dependencies]\n' + deps + '\n[patch.crates-io]\n'
                + f'openbao-sdk = {{ path = {json.dumps(str(sdk))} }}\n')
            (root / "src/lib.rs").write_text(body)
            run = subprocess.run(["cargo", "check", "--offline"], cwd=root, env=env,
                                 capture_output=True, text=True)
            if (run.returncode != 0) != bool(error) or (error and error not in run.stderr):
                raise RuntimeError(run.stderr)
        old_dep = f'openbao = {{ path = {json.dumps(str(shim))}'
        new_dep = f'openbao-sdk = {{ path = {json.dumps(str(sdk))} }}'
        check(old_dep + ' }', 'pub use openbao::Client;')
        check(new_dep, 'pub use openbao_sdk::Client;')
        check(old_dep + ' }\n' + new_dep, 'pub fn migrate(c: openbao::Client) -> openbao_sdk::Client { c }')
        check(f'openbao = {{ package = "openbao-sdk", path = {json.dumps(str(sdk))} }}',
              'pub use openbao::Client;')
        minimal = old_dep + ', default-features = false'
        check(minimal + ' }', '', 'openbao-sdk requires either the rustls-tls or native-tls feature')
        check(minimal + ', features = ["rustls-tls"] }', 'pub use openbao::Client;')
        check(minimal + ', features = ["rustls-tls", "raw-api"] }', '', 'Add feature "raw-api-acknowledged"')
        check(minimal + ', features = ["rustls-tls", "raw-api", "raw-api-acknowledged"] }',
              'pub use openbao::Client;')
    print("SDK and shim consumer compatibility verified")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="openbao-packages-") as directory:
        main(Path(directory))
