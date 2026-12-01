# openbao has moved to openbao-sdk

Starting with 2.3.0, this package re-exports the independently maintained
[openbao-sdk](https://crates.io/crates/openbao-sdk) implementation. Existing
`openbao::` imports and Cargo features continue to work.

For new projects, depend on `openbao-sdk = "2.3"` and import `openbao_sdk`.
To switch packages without changing imports, use this dependency instead:

```toml
[dependencies]
openbao = { package = "openbao-sdk", version = "2.3" }
```

See the [SDK documentation](https://docs.rs/openbao-sdk).
