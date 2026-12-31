# Request pipeline

[SkportAPI][skport.api.raw.SkportAPI] inherits the following lifecycle and
request methods. Signed game requests validate the target, check the cache
for eligible reads, acquire a credential and pass the response to
[`check_envelope()`][skport.errors.check_envelope]. Account and news helpers
use the external request path. Prefer the named helpers for each endpoint.

A successful signed write invalidates the selected account's cached results.
Writes never retry automatically. See [errors and retries](../guides/errors-and-retries.md)
and the [transport reference](transport.md).

::: skport.api.base.RequestAPI

::: skport.api.request.query_pairs

::: skport.api.request.canonical_query

::: skport.api.request.execute

::: skport.api.request.SAFE_METHODS
    options:
      show_attribute_values: true
