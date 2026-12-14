import asyncio
import json
import os
import tempfile
import unittest

from backend.ingestion.extract import UnsupportedFormat, extract_text
from backend.observability import JsonFormatter, Metrics, ObservabilityMiddleware
from backend.retrieval.hybrid import cosine, hybrid_retrieve, rrf, vector_retrieve, rerank
from backend.db.migrate import list_migrations
from evaluation.benchmark import run
from pipelines.generation.streaming import sse, stream_events
from training.export_dataset import eligible, export, scrub


class Phase2Tests(unittest.TestCase):
    def test_cosine_and_vector(self):
        self.assertAlmostEqual(cosine([1, 0], [1, 0]), 1.0)
        self.assertEqual(cosine([0, 0], [1, 0]), 0.0)
        with self.assertRaises(ValueError):
            cosine([1], [1, 2])
        recs = [{"chunk_id": "a", "text": "x", "embedding": [1, 0]}, {"chunk_id": "b", "text": "y", "embedding": [0, 1]}]
        self.assertEqual(vector_retrieve([1, 0.1], recs, 1)[0]["chunk_id"], "a")

    def test_rrf_and_hybrid(self):
        fused = rrf([[{"chunk_id": "a"}, {"chunk_id": "b"}], [{"chunk_id": "b"}, {"chunk_id": "a"}]])
        self.assertEqual({f["chunk_id"] for f in fused}, {"a", "b"})
        recs = [{"chunk_id": "a", "text": "postgres vector search", "embedding": [1, 0]},
                {"chunk_id": "b", "text": "unrelated cooking", "embedding": [0, 1]}]
        out = hybrid_retrieve("postgres search", recs, [1, 0], 1)
        self.assertEqual(out[0]["chunk_id"], "a")

    def test_cross_encoder_reranking_hook(self):
        class FakeCrossEncoder:
            def predict(self, pairs):
                self.pairs = pairs
                return [0.1, 0.9]
        model = FakeCrossEncoder()
        docs = [{"chunk_id": "a", "text": "first"}, {"chunk_id": "b", "text": "second"}]
        ranked = rerank("question", docs, 2, cross_encoder=model)
        self.assertEqual([d["chunk_id"] for d in ranked], ["b", "a"])
        self.assertEqual(len(model.pairs), 2)

    def test_ingestion(self):
        self.assertIn("hi", extract_text("a.txt", b"hi there"))
        self.assertNotIn("=", extract_text("a.csv", b"=cmd,ok\n").split(",")[0])
        with self.assertRaises(UnsupportedFormat):
            extract_text("a.exe", b"x")
        with self.assertRaises(ValueError):
            extract_text("a.txt", b"   ")
        with self.assertRaises(RuntimeError):
            extract_text("a.mp3", b"x")

    def test_streaming(self):
        async def toks():
            for t in ["a", "b"]:
                yield t
        async def collect():
            return [e async for e in stream_events(toks(), [], "q1")]
        events = asyncio.run(collect())
        self.assertTrue(events[0].startswith("event: sources"))
        self.assertIn('"answer": "ab"', events[-1])
        self.assertTrue(sse("x", {}).endswith("\n\n"))

        async def bad():
            raise RuntimeError("boom")
            yield
        async def collect_bad():
            return [e async for e in stream_events(bad(), [], "q")]
        self.assertIn("event: error", asyncio.run(collect_bad())[-1])

    def test_training_export(self):
        row = {"query": "mail me a@b.com", "answer": "call +1 555 123 4567", "faithfulness": 0.9,
               "answer_relevance": 0.9, "user_rating": 5, "consent_for_training": True}
        self.assertFalse(eligible(dict(row, consent_for_training=False)))
        self.assertFalse(eligible(dict(row, user_rating=2)))
        self.assertFalse(eligible(dict(row, faithfulness=0.8)))
        self.assertTrue(eligible(dict(row, answer_relevance=0.1)))
        self.assertNotIn("a@b.com", scrub(row["query"]))
        path = os.path.join(tempfile.mkdtemp(), "d.jsonl")
        self.assertEqual(export([row, dict(row, user_rating=1)], path), 1)
        self.assertNotIn("a@b.com", open(path).read())

    def test_benchmark_runs_and_is_bounded(self):
        out = run()
        for m in out["results"].values():
            self.assertTrue(all(0 <= v <= 1 for v in m.values()))
        json.dumps(out)

    def test_observability(self):
        m = Metrics()
        m.observe("/health", 200, 0.01)
        self.assertIn('neuroflow_requests_total{path="/health",status="200"} 1', m.render())
        sent = []

        async def app(scope, receive, send):
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b""})

        async def send(msg):
            sent.append(msg)
        scope = {"type": "http", "path": "/x", "method": "GET"}
        asyncio.run(ObservabilityMiddleware(app, m)(scope, None, send))
        self.assertIn(b"x-request-id", [h[0] for h in sent[0]["headers"]])
        import logging
        rec = logging.LogRecord("n", logging.INFO, "", 0, "msg", None, None)
        self.assertEqual(json.loads(JsonFormatter().format(rec))["msg"], "msg")

    def test_migrations_present(self):
        self.assertTrue(any("001_init" in p.name for p in list_migrations()))


if __name__ == "__main__":
    unittest.main()
