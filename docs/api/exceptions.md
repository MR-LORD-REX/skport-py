# Exceptions and response classification

Import these exception classes from `skport` or `skport.errors`. Catch the
most specific subclass you can handle first. The
[error guide](../guides/errors-and-retries.md) includes a complete example.

```text
SkportError
├── APIError
│   ├── ForbiddenError
│   │   └── PrivacyError
│   ├── TargetNotFound
│   ├── WikiNotFound
│   ├── AlreadyCheckedIn
│   ├── RateLimitError
│   └── ServerError
├── ConfigError
├── NetworkError
├── AuthError
├── PoolExhausted
├── TokenNotInPool
├── DecodeError
├── AssetError
├── MappingError
└── UnsupportedFormula
```

`TokenNotInPool` remains available for import. The current pool retains a
separate unit for an explicit owner token outside the viewer list.
The classification helpers below interpret the HTTP status and service
envelope together.

::: skport.errors.SkportError

::: skport.errors.ConfigError

::: skport.errors.NetworkError

::: skport.errors.AuthError

::: skport.errors.PoolExhausted

::: skport.errors.TokenNotInPool

::: skport.errors.APIError

::: skport.errors.ServerError

::: skport.errors.RateLimitError

::: skport.errors.AlreadyCheckedIn

::: skport.errors.ForbiddenError

::: skport.errors.PrivacyError

::: skport.errors.TargetNotFound

::: skport.errors.WikiNotFound

::: skport.errors.DecodeError

::: skport.errors.AssetError

::: skport.errors.MappingError

::: skport.errors.UnsupportedFormula

::: skport.errors.envelope

::: skport.errors.check_envelope

::: skport.errors.is_success

::: skport.errors.is_transient

::: skport.errors.AUTH_PATHS
    options:
      show_attribute_values: true

::: skport.errors.RATE_LIMIT_CODES
    options:
      show_attribute_values: true

::: skport.errors.TRANSIENT_STATUS
    options:
      show_attribute_values: true

::: skport.errors.ATTENDANCE_PATH
    options:
      show_attribute_values: true
