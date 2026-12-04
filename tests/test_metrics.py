import unittest
from evaluation.metrics import hit_rate,mrr
class MetricsTests(unittest.TestCase):
    def test_metrics(self):
        self.assertEqual(hit_rate([["a"],["b"]],[["a"],["c"]]),0.5)
        self.assertEqual(mrr([["b","a"]],[["a"]]),0.5)
    def test_empty(self):
        with self.assertRaises(ValueError): hit_rate([],[])
