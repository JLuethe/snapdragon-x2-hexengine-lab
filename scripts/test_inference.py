from pathlib import Path
import unittest
import sys
from inference import advise,select_binary

class InferenceTest(unittest.TestCase):
    def test_advice(self):
        cores=list(range(8))
        self.assertEqual(advise('llama',37,cores)[0],cores[:4])
        self.assertEqual(advise('llama',48,cores)[0],cores[:2])
        self.assertEqual(advise('llama',58,cores)[0],[])
        self.assertEqual(advise('nemotron_h_moe',37,cores)[0],cores[:2])
    def test_binary(self):
        python=Path(sys.executable)
        self.assertEqual(select_binary(python,None),python.resolve())
        self.assertEqual(select_binary(Path('.'),python),python.resolve())
        with self.assertRaises(FileNotFoundError):select_binary(Path('.'),None)
