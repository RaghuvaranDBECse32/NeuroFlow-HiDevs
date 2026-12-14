"""Ask a question against a running local NeuroFlow API."""
import os
from sdk.neuroflow_client import NeuroFlowClient

client = NeuroFlowClient(os.getenv("NEUROFLOW_URL", "http://127.0.0.1:8000"), os.environ["NEUROFLOW_TOKEN"])
print(client.query("Summarize the indexed documents"))
