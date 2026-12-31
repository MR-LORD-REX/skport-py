# Cache and diagnostics

The cache is local to the API instance and its language views. The API closes
its cache even if supplied by the caller. Metrics track individual signed
transport attempts. Configure logging only in the host application.

```python
from skport.logging import configure

configure(level="INFO")
print(client.api.metrics.counters)
```

The log filter limits accidental disclosure of recognized values.
Keep complete requests and account data out of logs.

::: skport.cache.TTLCache

::: skport.metrics.Metrics

::: skport.metrics.RequestMetric

::: skport.logging.configure

::: skport.logging.get_logger

::: skport.logging.RedactionFilter

::: skport.logging.fingerprint

::: skport.logging.redact_headers

::: skport.logging.REDACTED
    options:
      show_attribute_values: true

::: skport.logging.SENSITIVE_HEADERS
    options:
      show_attribute_values: true
