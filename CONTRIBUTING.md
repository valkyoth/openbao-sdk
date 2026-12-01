# Contributing

Contributions must preserve the crate's security posture.

## Local Checks

Run:

```sh
scripts/checks.sh
```

For release candidates, run:

```sh
scripts/stable_release_gate.sh
```

## Code Rules

- Do not add unsafe Rust.
- Do not log tokens, secret IDs, client tokens, wrapping tokens, passwords, or
  unwrapped secret payloads.
- Do not add an external dependency unless it removes meaningful risk or
  complexity.
- Validate every OpenBao path through the shared path helpers.
- Keep feature flags narrow and documented.
- Prefer explicit structs over untyped `serde_json::Value` in public APIs.
- Use `serde_json::Value` only for raw extension points or plugin payloads.
- Add tests for both success and failure cases.

## Dependency Rules

Before adding a dependency:

1. Confirm the latest version.
2. Confirm license compatibility with `MIT OR Apache-2.0`.
3. Confirm the crate is maintained.
4. Update `deny.toml` only with a written reason in the release plan.
5. Run `cargo deny check` and `cargo audit`.

## Release Rules

The release gate verifies both archives, including old- and new-name consumers.
After release approval, use the **Publish crate** workflow (`publish.yml`)
on the signed, protected release tag. Publish `openbao-sdk` first. Once its
exact version resolves on crates.io, dispatch the same workflow and tag for
`openbao`. The read-only job verifies the tag, tests the workspace and
packages the selected crate; only the approved publishing job gets an OIDC
identity. Do not configure a registry-token secret or yank old versions.

For example, dispatch the SDK job with
`gh workflow run publish.yml --ref v2.3.0 -f package=openbao-sdk`.
Use `-f package=openbao` for the shim after SDK publication.

Maintainer setup (required outside this repository):

1. In GitHub Settings, protect `v*` tags with an active ruleset restricting
   creation, updates and deletion. Protect changes to the publishing workflow
   on the release branch.
2. Create the GitHub environment `crates-io-release`. Allow release tags only,
   configure required reviewers and prevent self-review; ensure a different
   authorized reviewer is available. Verify the protection rules before use.
3. On crates.io configure each package's trusted publisher for
   `valkyoth/openbao-sdk`, workflow **filename** `publish.yml`, environment
   `crates-io-release`. Enable **Trusted Publishing Only** for each package
   once configured. Revoke obsolete release tokens.
4. If the new SDK needs a first-publication bootstrap, do that **only after**
   release approval, using the reviewed tag and a short-lived, narrowly scoped
   credential outside GitHub. Verify the SDK version and owners on crates.io,
   revoke the credential, configure trusted publishing, then use the workflow
   for the shim. Do not repeat the bootstrap for subsequent releases.

See the [crates.io trusted publishing guide](https://crates.io/docs/trusted-publishing).

Every release must have:

- a release-notes file under `release-notes/`;
- a passing release gate;
- generated SBOM evidence;
- reviewed `cargo audit` and `cargo deny` output;
- owner-provided pentest report before tagging.
