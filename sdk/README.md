# NeuroFlow Python client

Early standard-library client for the current prototype API. It supports health checks, file upload, query results, and server-sent event parsing. It does not yet implement automatic retries, async I/O, or all contracts in `docs/api-contracts.md`.

Install locally with `python -m pip install ./sdk`, then:

```python
from neuroflow_client import NeuroFlowClient

client = NeuroFlowClient("http://127.0.0.1:8000", token="your-token")
print(client.health())
print(client.upload("notes.txt"))
print(client.query("What does the document say?"))
```

`stream(query_id)` yields `(event_name, event_data)` pairs from the prototype SSE endpoint. Keep the token in an environment variable rather than source code in real applications.
