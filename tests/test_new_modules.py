import asyncio
import unittest
from backend.providers.base import Completion
from backend.providers.fallback import AllProvidersFailed, FallbackProvider
from evaluation.metrics.ranking import ndcg_at_k, precision_at_k, recall_at_k
from pipelines.executor import execute
from pipelines.handlers import default_handlers
from pipelines.registry import load_registry


class Bad:
    async def complete(self, messages, model=None):
        raise RuntimeError("down")


class Good:
    async def complete(self, messages, model=None):
        return Completion("ok", "m")


class NewModuleTests(unittest.TestCase):
    def test_fallback_uses_second_provider(self):
        fp = FallbackProvider({"a": Bad(), "b": Good()}, attempts=1)
        self.assertEqual(asyncio.run(fp.complete([])).text, "ok")

    def test_fallback_all_fail_and_circuit_opens(self):
        fp = FallbackProvider({"a": Bad()}, attempts=1, threshold=1)
        with self.assertRaises(AllProvidersFailed):
            asyncio.run(fp.complete([]))
        with self.assertRaises(AllProvidersFailed) as ctx:
            asyncio.run(fp.complete([]))
        self.assertIn("circuit", str(ctx.exception))

    def test_metrics(self):
        self.assertEqual(precision_at_k(["a", "b"], ["a"], 2), 0.5)
        self.assertEqual(recall_at_k(["a", "b"], ["a"], 2), 1.0)
        self.assertEqual(ndcg_at_k(["a", "b"], ["a"], 2), 1.0)
        self.assertEqual(recall_at_k(["a"], [], 1), 0.0)

    def test_pipelines_run_end_to_end(self):
        reg = load_registry("configs/pipelines.yaml")
        handlers = default_handlers(reg)
        recs = [{"chunk_id": "1", "document_id": "d", "title": "t", "text": "pgvector stores embeddings"}]
        out = asyncio.run(execute("fast-retrieval", reg, handlers, {"query": "pgvector", "records": recs}))
        self.assertIn("answer", out)
        ing = asyncio.run(execute("multimodal-processing", reg, handlers, {"filename": "a.pdf"}))
        self.assertTrue(ing["accepted"])
        with self.assertRaises(ValueError):
            asyncio.run(execute("multimodal-processing", reg, handlers, {"filename": "a.exe"}))


if __name__ == "__main__":
    unittest.main()
