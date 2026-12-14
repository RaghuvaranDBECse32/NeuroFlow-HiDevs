import time
import unittest
import asyncio
from backend.resilience.backpressure import Backpressure
from backend.resilience.circuit_breaker import CircuitBreaker, CircuitOpen
from backend.resilience.rate_limiter import TokenBucket
from pipelines.generation.prompt_builder import build_prompt
from pipelines.generation.citations import cite
from evaluation.metrics.context_precision import context_precision
from evaluation.metrics.context_recall import context_recall


class FoundationTests(unittest.TestCase):
    def test_backpressure_nonblocking_and_release(self):
        capacity = Backpressure(1)
        async def exercise():
            async with capacity.slot():
                with self.assertRaises(RuntimeError):
                    async with capacity.slot():
                        pass
            async with capacity.slot():
                return "released"
        self.assertEqual(asyncio.run(exercise()), "released")

    def test_circuit_opens_after_threshold_and_resets_on_success(self):
        breaker = CircuitBreaker(threshold=1)
        breaker.failure()
        with self.assertRaises(CircuitOpen):
            breaker.allow()
        breaker.opened_at = time.monotonic() - 1000
        breaker.allow()
        breaker.success()
        breaker.allow()

    def test_token_bucket_limits(self):
        bucket = TokenBucket(rate=0.01, capacity=1)
        self.assertTrue(bucket.consume())
        self.assertFalse(bucket.consume())

    def test_context_budget_and_citation(self):
        built = build_prompt("question", [{"id": "c1", "content": "one two three four"}], 2)
        self.assertEqual(built["context_words"], 2)
        self.assertIn("[c1]", built["user"])
        self.assertEqual(cite({"document_id": "d1"}), "[d1]")

    def test_context_metrics(self):
        self.assertEqual(context_precision(["a", "b"], {"a"}), 0.5)
        self.assertEqual(context_recall(["a"], {"a", "b"}), 0.5)


if __name__ == "__main__":
    unittest.main()
