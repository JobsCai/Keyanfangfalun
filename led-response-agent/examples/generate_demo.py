"""Explicitly synthetic, deterministic teaching fixtures; never experimental results."""
import csv
import json
import math
from pathlib import Path

root = Path(__file__).resolve().parent
dc_fields = 'id device source_type current_mA area_mm2 voltage_V power_mW wavelength_nm temperature_C drive optical_scope converged source'.split()
rows = []
for device, factor, temp in [('A', .10, 25), ('B', .12, 25), ('C', .13, 35)]:
    for j in [1, 5, 10, 20, 40]:
        current = j * .01 / .1
        rows.append(dict(zip(dc_fields, [f'{device}_{j}', device, 'measurement', current, .01, 3 + .02*j, factor*current, 450, temp, 'CW', 'calibrated_total', 'na', f'synthetic:{device}:J{j}'])))
rows.append(dict(zip(dc_fields, ['X_missing_area', 'X', 'measurement', 2, '', 3.4, .2, 450, 25, 'CW', 'calibrated_total', 'na', 'synthetic:missing_area'])))
rows.append(dict(zip(dc_fields, ['Y_unconverged', 'Y', 'simulation', 2, .01, 3.4, .2, 450, 25, 'CW', 'calibrated_total', 'false', 'synthetic:unconverged'])))
with (root / 'dc.csv').open('w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=dc_fields); w.writeheader(); w.writerows(rows)
ac_fields = 'trace device source_type bias_current_mA area_mm2 temperature_C drive response_kind reference_is_low_frequency frequency_Hz response source'.split()
rows = []
curves = [
    ('A_bw', 'A', 'amplitude', 'true', [(1,1),(5,1),(10,.9),(20,math.sqrt(.5)),(40,.4),(80,.2)]),
    ('B_bw', 'B', 'power', 'true', [(1,1),(5,1),(10,.9),(30,.5),(60,.2),(100,.08)]),
    ('C_no_crossing', 'C', 'db', 'true', [(1,0),(5,-.1),(10,-.3),(20,-.6)]),
    ('D_relative', 'D', 'db', 'false', [(10,-1),(20,-2),(40,-5),(80,-9)]),
    ('E_duplicate', 'E', 'db', 'true', [(1,0),(10,-1),(10,-2),(40,-6)]),
]
for trace, device, kind, low, pairs in curves:
    for n, (freq, value) in enumerate(pairs, 1):
        rows.append(dict(zip(ac_fields, [trace, device, 'measurement', 2, .01, 25, 'CW', kind, low, freq*1e6, value, f'synthetic:{trace}:point{n}'])))
with (root / 'frequency.csv').open('w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=ac_fields); w.writeheader(); w.writerows(rows)
(root / 'dataset.json').write_text(json.dumps({'kind':'synthetic','description':'全部数值由 generate_demo.py 构造，用于展示方法和验证程序；不代表真实器件、实验或仿真结果。','generator':'generate_demo.py','expected':{'A_power_at_J20_mW':.2,'B_power_at_J20_mW':.24,'B_power_change_percent':20,'A_bandwidth_MHz':20,'B_bandwidth_MHz':30}}, ensure_ascii=False, indent=2), encoding='utf-8')
print('Generated synthetic teaching inputs.')
