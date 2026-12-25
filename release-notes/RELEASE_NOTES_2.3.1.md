# SDK and compatibility package maintenance

Version: 2.3.1

Both packages retain the 2.3.0 feature surface and Rust 1.90 minimum.
Rust 1.101.0 is the primary development and CI toolchain.

Request spans retain only the exact health endpoint and otherwise use
`/v1/<redacted>`. Debug output for `WrapInfo` and `WrappingLookup` now
redacts creation paths without changing the public fields.

The OpenBao 2.7.4 profile retains the 2.7.3 operation inventory. The server
schema adds lowercase annotations for PKI, SSH and Transit and deprecates
`tidy_revocation_list` in two PKI requests. No paths or operations were removed.

Updated base64-ng to 2.1.4 with the same optional `alloc` feature.
Updated getrandom, OpenSSL, rand, rustix, sanitization,
sanitization-secrecy, Serde, serde_json,
Tokio and tracing. Refreshed the workspace, fuzz and native TLS fixture
lockfiles, cargo-deny and the pinned CI installer.

The reviewed LDAP auth, LDAP secrets, Kerberos and RADIUS plugin versions
are unchanged. Image signature verification and server-only captures do
not confer SDK compatibility or extend supported plugin/server pairs.
