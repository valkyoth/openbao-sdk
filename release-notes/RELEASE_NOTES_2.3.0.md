# SDK package migration

Version: 2.3.0

The implementation is now published as `openbao-sdk` (Rust import:
`openbao_sdk`). The `openbao` package re-exports it for existing consumers.
Both packages retain the Rust 1.90 MSRV. This migration adds no server
versions, plugin combinations, or feature acknowledgements.
