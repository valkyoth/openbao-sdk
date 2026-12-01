#!/usr/bin/env sh
set -eu

mkdir -p target/sbom
sbom=target/sbom/openbao-sdk.cdx.json
tmp=$(mktemp "$sbom.XXXXXXXX")
trap 'rm -f -- "$tmp"' EXIT
cargo sbom --cargo-package openbao-sdk --output-format cyclone_dx_json_1_5 > "$tmp"
version=$(sed -n 's/^version = "\([^"]*\)"$/\1/p' Cargo.toml)
jq -se --arg version "$version" '
  length == 1 and (.[0].metadata.component | .name == "openbao-sdk" and
    ([.components[] | [.name, .version]] == [["openbao-sdk", $version]]))
' "$tmp" >/dev/null
mv -- "$tmp" "$sbom"
echo "SBOM written to $sbom"
