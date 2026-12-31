# Authentication

`skport.auth` exports the following types. Applications generally pass account
tokens to [SkportClient][skport.client.SkportClient], which constructs the
pool and handles cleanup. See [account tokens](../getting-started/account-tokens.md)
for safe setup and the difference between viewer and owner calls.

A credential can contain sensitive values even if its representation omits
them. Keep credential objects, persistent files and login response bodies private.

::: skport.auth.pool.TokenPool

::: skport.auth.pool.PoolUnit

::: skport.auth.credential.Credential

::: skport.auth.flow.AuthFlow

::: skport.auth.store.CredentialStore
