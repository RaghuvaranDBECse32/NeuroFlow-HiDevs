import unittest
from backend.core import chunks,retrieve,answer
class CoreTests(unittest.TestCase):
    def test_chunks(self): self.assertEqual(chunks('a b c d',3,1),['a b c','c d'])
    def test_retrieve(self): self.assertEqual(retrieve('apple',[{'text':'banana'},{'text':'apple fruit'}])[0]['text'],'apple fruit')
    def test_empty(self): self.assertEqual(retrieve('apple',[{'text':'banana'}]),[])
    def test_budget(self): self.assertEqual(answer('a',[{'text':'a b c'}],2)[0],'a b')
