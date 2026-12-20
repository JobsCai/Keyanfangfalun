import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import digitize_figure5 as d


class DigitizationTests(unittest.TestCase):
    def test_published_figure_yields_six_curves(self):
        paper = ROOT / 'assets' / 'benchmark_paper.pdf'
        image = d.extract_figure_image(paper)
        self.assertEqual(image.size, (1975, 1126))
        with tempfile.TemporaryDirectory() as folder:
            result = d.run(paper, Path(folder), plots=False)
            self.assertEqual(result['input_mode'], 'paper_image')
            self.assertEqual(len(result['comparison']), 3)
            self.assertTrue(all(x['matched_points'] > 30 for x in result['comparison']))
            self.assertLess(result['comparison'][2]['RMSE_percentage_points'], 0.1)

    def test_provided_experiment_and_simulation_data(self):
        paper = ROOT / 'assets' / 'benchmark_paper.pdf'
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            files = []
            for name, values in [('experiment', [0.1, 1, 1.5, 1.2, 1.0]),
                                 ('simulation', [0.1, 0.9, 1.4, 1.1, 0.9])]:
                path = folder / (name + '.csv')
                with path.open('w', encoding='utf-8', newline='') as stream:
                    writer = csv.writer(stream)
                    writer.writerow(['color', 'voltage_V', 'EQE_percent'])
                    writer.writerows([['red', x, y] for x, y in zip(range(1, 6), values)])
                files.append(path)
            result = d.run(paper, folder / 'output', plots=False,
                           experiment_data=files[0], simulation_data=files[1])
            self.assertEqual(result['input_mode'], 'provided_csv')
            self.assertEqual(len(result['comparison']), 1)
            self.assertIsNone(result['source_image_sha256'])


if __name__ == '__main__':
    unittest.main()
