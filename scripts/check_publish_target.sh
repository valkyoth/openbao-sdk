#!/usr/bin/env bash
set -eu
case ${2-} in
  openbao-sdk|openbao) ;;
  *) echo "Unexpected release package" >&2; exit 1 ;;
esac
version=$(sed -n 's/^version = "\([0-9][0-9.]*\)"$/\1/p' Cargo.toml)
shim_version=$(sed -n 's/^version = "\([0-9][0-9.]*\)"$/\1/p' crates/openbao/Cargo.toml)
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ && $version == "$shim_version" &&
   ${1-} == "refs/tags/v$version" ]] || {
  echo "Expected a release tag matching both manifests" >&2; exit 1;
}
