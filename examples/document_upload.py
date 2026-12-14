"""Upload one supported document to a running local NeuroFlow API."""
import os
import sys
from sdk.neuroflow_client import NeuroFlowClient

if len(sys.argv) != 2:
    raise SystemExit("usage: python examples/document_upload.py PATH")
client = NeuroFlowClient(os.getenv("NEUROFLOW_URL", "http://127.0.0.1:8000"), os.environ["NEUROFLOW_TOKEN"])
print(client.upload(sys.argv[1]))
