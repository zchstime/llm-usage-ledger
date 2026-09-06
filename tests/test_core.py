import unittest
from llm_usage_ledger.__main__ import calculate, summarize

class Tests(unittest.TestCase):
    def test_cost_and_groups(self):
        events=[{"model":"demo","project":"app","input_tokens":1_000_000,"output_tokens":500_000}]
        rows=calculate(events,{"demo":{"input_per_million":2,"output_per_million":4}})
        self.assertEqual(rows[0]["cost"],4)
        self.assertEqual(summarize(rows)["app / demo"]["requests"],1)

if __name__ == "__main__": unittest.main()
