import copy
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import analyze as a

class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.dc = a.read_csv(ROOT / 'examples/dc.csv', a.DC_FIELDS)
        self.ac = a.read_csv(ROOT / 'examples/frequency.csv', a.AC_FIELDS)

    def curve(self, trace='A_bw'):
        return copy.deepcopy([r for r in self.ac if r['trace'] == trace])

    def test_units_and_efficiency(self):
        valid, issues = a.audit_dc(self.dc)
        p = next(r for r in valid if r['id'] == 'A_20')
        self.assertAlmostEqual(p['J_A_cm2'], 20)
        self.assertAlmostEqual(p['WPE_percent'], 100*.2/(2*3.4))
        self.assertAlmostEqual(p['EQE_narrowband_percent'], 100*.2*450/(2*a.HC_EV_NM))
        self.assertEqual(len(valid), 15); self.assertEqual(len(issues), 2)

    def test_missing_area_and_unconverged_excluded(self):
        valid, issues = a.audit_dc(self.dc)
        self.assertEqual({r['record'] for r in issues}, {'X_missing_area', 'Y_unconverged'})

    def test_temperature_blocks_comparison(self):
        valid, _ = a.audit_dc(self.dc)
        _, c = a.compare_dc(valid, 20, 'A')
        b = next(r for r in c if r['device'] == 'B')
        self.assertAlmostEqual(b['power_change_percent'], 20)
        self.assertEqual(next(r for r in c if r['device'] == 'C')['status'], 'blocked')

    def test_source_type_blocks_comparison(self):
        valid, _ = a.audit_dc(self.dc)
        for r in valid:
            if r['device'] == 'B': r['source_type'] = 'simulation'
        _, c = a.compare_dc(valid, 20, 'A')
        self.assertEqual(next(r for r in c if r['device'] == 'B')['status'], 'blocked')

    def test_no_extrapolation(self):
        valid, _ = a.audit_dc(self.dc)
        points, _ = a.compare_dc(valid, 100, 'A')
        self.assertTrue(all(p['status'] == 'unavailable' for p in points))

    def test_interpolation(self):
        valid, _ = a.audit_dc(self.dc)
        point = a.at_current_density([r for r in valid if r['device'] == 'A'], 15)
        self.assertAlmostEqual(point['values']['power_mW'], .15)
        self.assertEqual(point['method'], 'linear_in_J')
        self.assertEqual(len(point['sources']), 2)

    def test_duplicate_ids_all_excluded(self):
        rows = self.dc[:2] + [copy.deepcopy(self.dc[0])]
        valid, issues = a.audit_dc(rows)
        self.assertEqual(len(valid), 1); self.assertEqual(len(issues), 2)

    def test_duplicate_j_requires_review(self):
        valid, _ = a.audit_dc(self.dc[:2])
        result = a.at_current_density(valid + [valid[0]], 1)
        self.assertEqual(result['status'], 'review')

    def test_nonfinite_is_rejected(self):
        for value in ['nan', 'inf', '-inf']:
            row = copy.deepcopy(self.dc[0]); row['power_mW'] = value
            self.assertEqual(a.audit_dc([row])[0], [])

    def test_zero_power_is_preserved(self):
        row = copy.deepcopy(self.dc[0]); row['power_mW'] = '0'
        valid, _ = a.audit_dc([row])
        self.assertEqual(valid[0]['WPE_percent'], 0)

    def test_amplitude_and_power_conventions(self):
        results = {r['trace']:r for r in a.bandwidth(self.ac)}
        self.assertAlmostEqual(results['A_bw']['bandwidth_Hz'], 20e6)
        self.assertAlmostEqual(results['B_bw']['bandwidth_Hz'], 30e6)

    def test_no_crossing_does_not_invent_bandwidth(self):
        result = a.bandwidth(self.curve('C_no_crossing'))[0]
        self.assertEqual(result['status'], 'no_crossing')
        self.assertIsNone(result['bandwidth_Hz'])

    def test_relative_reference_is_not_absolute_bandwidth(self):
        result = a.bandwidth(self.curve('D_relative'))[0]
        self.assertEqual(result['status'], 'relative_only')
        expected = 20e6*2**((a.THRESHOLD+1)/(-3))
        self.assertAlmostEqual(result['bandwidth_Hz'], expected)

    def test_duplicate_frequency_rejected(self):
        self.assertEqual(a.bandwidth(self.curve('E_duplicate'))[0]['status'], 'excluded')

    def test_unordered_frequency_is_sorted(self):
        rows = self.curve(); rows.reverse()
        self.assertAlmostEqual(a.bandwidth(rows)[0]['bandwidth_Hz'], 20e6)

    def test_inconsistent_metadata_rejected(self):
        rows = self.curve(); rows[-1]['response_kind'] = 'power'
        self.assertEqual(a.bandwidth(rows)[0]['status'], 'excluded')

    def test_zero_linear_response_rejected(self):
        rows = self.curve(); rows[-1]['response'] = '0'
        self.assertEqual(a.bandwidth(rows)[0]['status'], 'excluded')

    def test_multiple_crossings_flagged(self):
        rows = self.curve()
        values = [1, .5, 1, .5, .4, .2]
        for r, v in zip(rows, values): r['response'] = str(v)
        result = a.bandwidth(rows)[0]
        self.assertEqual(result['crossing_count'], 2)
        self.assertTrue(result['warnings'])

    def test_run_and_input_integrity(self):
        before = a.inspect(ROOT / 'examples')['files']
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / 'run'
            result = a.run(ROOT / 'examples', out, plots=False)
            self.assertEqual(result['valid_dc'], 15)
            self.assertTrue((out/'report.html').is_file())
            self.assertEqual(json.loads((out/'trace.json').read_text(encoding='utf-8'))['executor'], 'deterministic_tools')
            with self.assertRaises(ValueError): a.run(ROOT / 'examples', out, plots=False)
        self.assertEqual(before, a.inspect(ROOT / 'examples')['files'])

    def test_csv_schema_error(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)/'bad.csv'; p.write_text('id,device\nx,A\n', encoding='utf-8')
            with self.assertRaises(ValueError): a.read_csv(p, a.DC_FIELDS)

    def test_input_directory_cannot_be_output(self):
        with self.assertRaises(ValueError): a.run(ROOT/'examples', ROOT/'examples', plots=False)

if __name__ == '__main__':
    unittest.main()
