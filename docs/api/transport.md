# HTTP transport and retry policy

`skport.transport` exports the session, retry policy and request preparation
helpers. The [API layer](requests.md) orchestrates retries and envelope checks.
A transport request performs one send.

For shared sessions, the caller closes any injected `aiohttp.ClientSession`.
Avoid logging request headers, signed data or response bodies.

::: skport.transport.session.Transport

::: skport.transport.session.RawResponse

::: skport.transport.retry.RetryPolicy

::: skport.transport.retry.retry_after_seconds

::: skport.transport.headers.RequestSignature

::: skport.transport.headers.account_headers

::: skport.transport.headers.game_headers

::: skport.transport.headers.plain_headers

::: skport.transport.signer.compact_json

::: skport.transport.signer.base_headers

::: skport.transport.signer.sign

::: skport.transport.signer.sign_payload
