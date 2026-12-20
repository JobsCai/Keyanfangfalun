import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import benchmark


class BenchmarkTests(unittest.TestCase):
    def test_paper_identity_and_published_values(self):
        result = benchmark.verify_paper(ROOT / 'assets' / 'benchmark_paper.pdf')
        self.assertEqual(result['doi'], benchmark.PAPER_DOI)
        self.assertEqual(result['pages'], 11)

    def test_same_voltage_differences(self):
        rows = benchmark.calculate()
        self.assertEqual([row['voltage_V'] for row in rows], [6.0, 7.6, 8.0])
        self.assertAlmostEqual(rows[0]['luminance_relative_difference_percent'], -17.1725904579)
        self.assertAlmostEqual(rows[1]['EQE_difference_percentage_points'], -0.9)
        self.assertEqual(rows[2]['EQE_difference_percentage_points'], 0)

    def test_output_records_paper_hash_and_source(self):
        with TemporaryDirectory() as folder:
            result = benchmark.run(ROOT / 'assets' / 'benchmark_paper.pdf', Path(folder))
            self.assertTrue((Path(folder) / 'benchmark_table.csv').exists())
            self.assertEqual(len(result['paper']['sha256']), 64)
            self.assertIn('page 6', result['rows'][0]['source']['measured'])


if __name__ == '__main__':
    unittest.main()
