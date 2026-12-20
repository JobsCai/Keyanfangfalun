"""LED response analysis with Origin-template-first plotting. Python 3.10+."""
from __future__ import annotations
import argparse
import csv
import hashlib
import html
import json
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

VERSION = '1.1.0'
THRESHOLD = -10 * math.log10(2)
HC_EV_NM = 1239.8419843320026
DC_FIELDS = 'id device source_type current_mA area_mm2 voltage_V power_mW wavelength_nm temperature_C drive optical_scope converged source'.split()
AC_FIELDS = 'trace device source_type bias_current_mA area_mm2 temperature_C drive response_kind reference_is_low_frequency frequency_Hz response source'.split()

def number(value, name):
    try:
        x = float(value)
    except (ValueError, TypeError):
        raise ValueError(f'{name} 缺失或不是数值')
    if not math.isfinite(x):
        raise ValueError(f'{name} 必须是有限数值')
    return x

def read_csv(path, fields):
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        missing = set(fields) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f'{Path(path).name} 缺少列: {", ".join(sorted(missing))}')
        result = []
        for line, row in enumerate(reader, 2):
            if None in row:
                raise ValueError(f'{Path(path).name}:{line} 列数多于表头')
            row = {k: (v or '').strip() for k, v in row.items()}
            row['_row'] = line
            result.append(row)
        return result

def inspect(folder):
    folder = Path(folder)
    info = {'version': VERSION, 'files': [], 'capabilities': []}
    for name, cap in [('dc.csv', 'dc'), ('frequency.csv', 'bandwidth')]:
        p = folder / name
        if p.exists():
            info['files'].append({'name': name, 'bytes': p.stat().st_size,
                'sha256': hashlib.sha256(p.read_bytes()).hexdigest()})
            info['capabilities'].append(cap)
    if not info['files']:
        raise ValueError('目录中没有 dc.csv 或 frequency.csv；请按字段字典导出数据')
    meta = folder / 'dataset.json'
    info['dataset'] = json.loads(meta.read_text(encoding='utf-8-sig')) if meta.exists() else {'kind': 'unspecified', 'description': '未声明来源性质，请补充 dataset.json'}
    if meta.exists():
        info['files'].append({'name': meta.name, 'bytes': meta.stat().st_size,
            'sha256': hashlib.sha256(meta.read_bytes()).hexdigest()})
    return info

def audit_dc(rows):
    valid, issues, seen = [], [], set()
    counts = defaultdict(int)
    for r in rows:
        counts[r['id']] += 1
    for r in rows:
        try:
            for key in DC_FIELDS:
                if not r[key]:
                    raise ValueError(f'{key} 缺失')
            if counts[r['id']] != 1:
                raise ValueError('id 重复，所有同名记录均暂缓使用')
            if r['source_type'] not in ('simulation', 'measurement'):
                raise ValueError('source_type 只能为 simulation 或 measurement')
            if r['converged'] not in ('true', 'false', 'na'):
                raise ValueError('converged 只能为 true false na')
            if r['source_type'] == 'simulation' and r['converged'] != 'true':
                raise ValueError('仿真未声明收敛')
            vals = {k: number(r[k], k) for k in ['current_mA', 'area_mm2', 'voltage_V', 'power_mW', 'wavelength_nm', 'temperature_C']}
            if vals['area_mm2'] <= 0 or vals['wavelength_nm'] <= 0:
                raise ValueError('面积和波长必须大于零')
            if vals['current_mA'] <= 0 or vals['voltage_V'] <= 0 or vals['power_mW'] < 0:
                raise ValueError('本工具仅分析正向发光工作点；I、V 必须为正，P 不得为负')
            q = {**r, **vals}
            q['J_A_cm2'] = 0.1 * vals['current_mA'] / vals['area_mm2']
            q['WPE_percent'] = 100 * vals['power_mW'] / (vals['current_mA'] * vals['voltage_V'])
            q['EQE_narrowband_percent'] = 100 * vals['power_mW'] * vals['wavelength_nm'] / (HC_EV_NM * vals['current_mA'])
            q['power_density_W_cm2'] = 0.1 * vals['power_mW'] / vals['area_mm2']
            valid.append(q)
            if q['WPE_percent'] > 100 or q['EQE_narrowband_percent'] > 100:
                issues.append({'record': r['id'], 'row': r['_row'], 'severity': 'warning', 'reason': '效率超过 100%，请复核单位和光功率测量范围，不作自动截断'})
        except ValueError as e:
            issues.append({'record': r.get('id'), 'row': r['_row'], 'severity': 'excluded', 'reason': str(e)})
    return valid, issues

def condition_key(r):
    return tuple(r[k] for k in ['source_type', 'temperature_C', 'drive', 'optical_scope'])

def at_current_density(records, target):
    records = sorted(records, key=lambda x: x['J_A_cm2'])
    js = [r['J_A_cm2'] for r in records]
    if len(set(js)) != len(js):
        return {'status': 'review', 'reason': '存在重复电流密度；需先明确独立重复与聚合规则'}
    if target < js[0] or target > js[-1]:
        return {'status': 'unavailable', 'reason': '目标超出采样范围，不外推'}
    fields = ['power_mW', 'voltage_V', 'WPE_percent', 'EQE_narrowband_percent', 'power_density_W_cm2']
    for r in records:
        if math.isclose(target, r['J_A_cm2'], rel_tol=1e-10, abs_tol=1e-12):
            return {'status': 'ok', 'method': 'sample', 'values': {k: r[k] for k in fields}, 'sources': [r['source']], 'rows': [r['_row']]}
    for a, b in zip(records, records[1:]):
        if a['J_A_cm2'] < target < b['J_A_cm2']:
            w = (target - a['J_A_cm2']) / (b['J_A_cm2'] - a['J_A_cm2'])
            return {'status': 'ok', 'method': 'linear_in_J', 'values': {k: a[k] + w * (b[k] - a[k]) for k in fields},
                'bracket_J': [a['J_A_cm2'], b['J_A_cm2']], 'sources': [a['source'], b['source']], 'rows': [a['_row'], b['_row']]}
    raise ValueError('无法匹配工作点')

def compare_dc(valid, target, baseline):
    groups = defaultdict(list)
    for r in valid:
        groups[(r['device'], condition_key(r))].append(r)
    points = []
    for (device, conditions), rows in sorted(groups.items()):
        points.append({'device': device, 'conditions': list(conditions), 'target_J_A_cm2': target, **at_current_density(rows, target)})
    comparisons = []
    for p in points:
        if p['device'] == baseline or p['status'] != 'ok':
            continue
        matches = [b for b in points if b['device'] == baseline and b['conditions'] == p['conditions'] and b['status'] == 'ok']
        if len(matches) != 1:
            comparisons.append({'device': p['device'], 'baseline': baseline, 'status': 'blocked', 'reason': '缺少相同来源类型、温度、驱动和光功率测量范围的基准工作点'})
        else:
            b = matches[0]
            p0 = b['values']['power_mW']
            comparisons.append({'device': p['device'], 'baseline': baseline, 'status': 'ok' if p0 else 'blocked',
                'reason': '仅为所记录条件下的数值差异，不证明因果机制' if p0 else '基准光功率为零，无法计算相对变化',
                'power_change_percent': 100 * (p['values']['power_mW'] / p0 - 1) if p0 else None,
                'sources': b['sources'] + p['sources']})
    return points, comparisons

def bandwidth(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r['trace']].append(r)
    results = []
    metadata = ['device', 'source_type', 'bias_current_mA', 'area_mm2', 'temperature_C', 'drive', 'response_kind', 'reference_is_low_frequency']
    for trace, group in sorted(groups.items()):
        result = {'trace': trace, 'device': group[0]['device'], 'sources': [r['source'] for r in group], 'warnings': []}
        try:
            if not trace or len(group) < 2:
                raise ValueError('曲线名称为空或频点少于两个')
            for r in group:
                for k in AC_FIELDS:
                    if not r[k]:
                        raise ValueError(f'{k} 缺失')
            for k in metadata:
                if len({r[k] for r in group}) != 1:
                    raise ValueError(f'同一曲线的 {k} 不一致')
            g = group[0]
            if g['source_type'] not in ('measurement', 'simulation'):
                raise ValueError('source_type 无效')
            if g['reference_is_low_frequency'] not in ('true', 'false'):
                raise ValueError('必须声明参考频率是否属于低频平台')
            i, area = number(g['bias_current_mA'], 'bias_current_mA'), number(g['area_mm2'], 'area_mm2')
            if i <= 0 or area <= 0:
                raise ValueError('偏置电流和面积必须为正')
            number(g['temperature_C'], 'temperature_C')
            result['bias_J_A_cm2'] = .1 * i / area
            samples = sorted((number(r['frequency_Hz'], 'frequency_Hz'), number(r['response'], 'response'), r['_row']) for r in group)
            freqs = [s[0] for s in samples]
            if min(freqs) <= 0 or len(set(freqs)) != len(freqs):
                raise ValueError('频率必须为正且不能重复')
            kind = g['response_kind']
            values = [s[1] for s in samples]
            if kind in ('amplitude', 'power'):
                if min(values) <= 0:
                    raise ValueError('线性响应必须为正；零值或负值需核查噪声底')
                factor = 20 if kind == 'amplitude' else 10
                db = [factor * math.log10(x / values[0]) for x in values]
            elif kind == 'db':
                db = [x - values[0] for x in values]
            else:
                raise ValueError('response_kind 只能为 amplitude power db')
            result.update({'frequency_Hz': freqs, 'relative_db': db, 'reference_Hz': freqs[0],
                'reference_is_low_frequency': g['reference_is_low_frequency'] == 'true', 'threshold_db': THRESHOLD})
            if g['reference_is_low_frequency'] != 'true':
                result['warnings'].append('未确认低频平台；仅为相对首频点的半功率交点，不称为绝对调制带宽')
            if any(b > a + .2 for a, b in zip(db, db[1:])):
                result['warnings'].append('响应非单调，报告首个向下交点并建议检查共振或噪声')
            crossings = []
            for n in range(len(freqs) - 1):
                if db[n] > THRESHOLD >= db[n + 1]:
                    w = (THRESHOLD - db[n]) / (db[n + 1] - db[n])
                    f = freqs[n] * (freqs[n + 1] / freqs[n]) ** w
                    crossings.append((f, n))
            if not crossings:
                result.update(status='no_crossing', bandwidth_Hz=None, reason='采样范围内没有半功率交点，不能报告带宽数值')
            else:
                f, n = crossings[0]
                result.update(status='ok' if g['reference_is_low_frequency'] == 'true' else 'relative_only', bandwidth_Hz=f,
                    bracket_Hz=[freqs[n], freqs[n + 1]], bracket_rows=[samples[n][2], samples[n + 1][2]], crossing_count=len(crossings))
                if freqs[n + 1] / freqs[n] > 3:
                    result['warnings'].append('交点附近采样稀疏，建议加密频点')
                if len(crossings) > 1:
                    result['warnings'].append('存在多个向下交点，需人工复核')
        except ValueError as e:
            result.update(status='excluded', bandwidth_Hz=None, reason=str(e))
        results.append(result)
    return results

def audit(folder):
    inventory = inspect(folder)
    dc, issues = audit_dc(read_csv(Path(folder) / 'dc.csv', DC_FIELDS)) if 'dc' in inventory['capabilities'] else ([], [])
    ac = bandwidth(read_csv(Path(folder) / 'frequency.csv', AC_FIELDS)) if 'bandwidth' in inventory['capabilities'] else []
    return {'inventory': inventory, 'dc_valid': dc, 'dc_issues': issues, 'frequency': ac}


def dump_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')

def render_html(result, images):
    esc = lambda x: html.escape(str(x))
    def table(headers, rows):
        return '<table><thead><tr>' + ''.join(f'<th>{esc(h)}</th>' for h in headers) + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{esc(v)}</td>' for v in row) + '</tr>' for row in rows) + '</tbody></table>'
    def fmt(v):
        return '—' if v is None else f'{v:.6g}'
    kind = result['inventory']['dataset'].get('kind', 'unspecified')
    body = f'<p class="eyebrow">LED RESPONSE AGENT · {VERSION}</p><h1>光电响应分析报告</h1><p class="lead">检查条件，计算指标，保留每一项结果的依据。</p><div class="notice">数据性质：{esc(kind)}。{esc(result["inventory"]["dataset"].get("description", ""))}</div>'
    body += f'<div class="stats"><div><b>{len(result["dc_valid"])}</b>有效直流记录</div><div><b>{len(result["dc_issues"])}</b>直流复核项</div><div><b>{len(result["frequency"])}</b>频率响应曲线</div></div>'
    body += '<h2>任务与运行计划</h2><p>' + esc(result['task']) + '</p><ol>' + ''.join('<li>' + esc(s) + '</li>' for s in result['plan']) + '</ol>'
    body += '<h2>同电流密度工作点</h2><p>目标 J = ' + fmt(result['target_J_A_cm2']) + ' A/cm²。以下效率使用输出光功率；EQE 为窄带近似，宽光谱需积分光子通量。</p>'
    body += table(['器件', '状态', '光功率 mW', 'WPE %', '近似 EQE %', '方法或原因'], [[p['device'], p['status'], fmt(p.get('values', {}).get('power_mW')), fmt(p.get('values', {}).get('WPE_percent')), fmt(p.get('values', {}).get('EQE_narrowband_percent')), p.get('method', p.get('reason'))] for p in result['working_points']])
    body += table(['比较器件', '基准', '状态', '光功率变化 %', '解释'], [[p['device'], p['baseline'], p['status'], fmt(p.get('power_change_percent')), p['reason']] for p in result['comparisons']])
    body += '<h2>频率响应</h2><p>幅值使用 20 log10，功率响应使用 10 log10；在 log10(f) 与 dB 坐标间插值。阈值为 −3.0103 dB。</p>'
    body += table(['曲线', '状态', '交点 MHz', '参考 MHz', '说明'], [[r['trace'], r['status'], fmt(r['bandwidth_Hz'] / 1e6 if r['bandwidth_Hz'] else None), fmt(r.get('reference_Hz', 0) / 1e6), '；'.join([r.get('reason', '')] + r['warnings'])] for r in result['frequency']])
    if result.get('plotting'):
        backend = 'Origin' if result['plotting']['backend'] == 'origin' else 'Python / matplotlib'
        body += '<h2>绘图软件与模板</h2><p>本次使用 ' + backend + '，样式依据用户提供的发射带宽模板。<a href="plotting.json">查看绘图设置</a>。'
        if result['plotting']['backend'] == 'origin':
            body += '<a href="plots.opju">打开 Origin 工程</a>。'
        body += '</p>'
    for image in images:
        body += f'<figure><img src="{image}" alt="{image}"><figcaption>有效记录按条件分组显示；绘图不自动证明组间可比性。</figcaption></figure>'
        stem = Path(image).stem
        body += f'<p><a href="{stem}.pdf">PDF 图像</a> · <a href="{stem}.svg">SVG 图像</a></p>'
    body += '<h2>数据复核清单</h2>' + table(['记录', 'CSV 行号', '级别', '原因'], [[i['record'], i['row'], i['severity'], i['reason']] for i in result['dc_issues']])
    body += '<h2>可追溯文件</h2><p><a href="results.json">完整结果 JSON</a> · <a href="audit.json">检查记录</a> · <a href="trace.json">工具运行记录</a> · <a href="processed_dc.csv">处理后工作点</a></p>'
    body += table(['输入文件', 'SHA256'], [[f['name'], f['sha256']] for f in result['inventory']['files']])
    body += '<p class="foot">结论范围：本报告展示计算和条件筛选结果，不自动推断材料机理。仿真收敛字段依赖输入记录，不能替代求解器原始日志审核。未进行独立重复实验时，不生成误差棒或统计显著性。</p>'
    return '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>光电响应分析报告</title><style>body{font-family:"Microsoft YaHei",sans-serif;background:#f2f5f9;color:#16283f;max-width:1040px;margin:0 auto;padding:44px 28px;line-height:1.7}h1{font-size:38px;margin:8px 0}h2{margin-top:34px;font-size:23px}.eyebrow{letter-spacing:2px;color:#087c88;font-weight:bold}.lead{color:#566578}.notice{padding:16px 20px;background:#e3f3f3;border-left:4px solid #087c88}.stats{display:flex;gap:16px;margin:24px 0}.stats div{background:white;flex:1;padding:18px;border-radius:10px}.stats b{display:block;font-size:32px;color:#087c88}table{border-collapse:collapse;width:100%;font-size:13px;margin:16px 0;background:white}td,th{border:1px solid #d8e0e9;padding:10px;text-align:left;overflow-wrap:anywhere}th{background:#183249;color:white}tr:nth-child(even){background:#f5f8fb}figure{margin:24px 0;background:white;padding:12px}img{width:100%}figcaption,.foot{font-size:12px;color:#64748b}a{color:#007d8b}@media print{body{background:white;padding:0}figure,table{break-inside:avoid}}</style><body>' + body + '</body></html>'

def run(folder, out, target=20., baseline='A', task='比较同电流密度下的光输出并提取调制带宽', plots=True, missing_origin='ask'):
    target = number(target, 'target_J_A_cm2')
    if target <= 0:
        raise ValueError('目标电流密度必须为正')
    folder, out = Path(folder).resolve(), Path(out).resolve()
    if out == folder or out in folder.parents:
        raise ValueError('输出目录不得等于输入目录或包含输入目录')
    # Immutable run folders avoid mixing stale figures with a later run.
    if out.exists() and any(out.iterdir()):
        raise ValueError('输出目录非空，请选择新的运行目录，保留旧结果')
    result = audit(folder)
    out.mkdir(parents=True, exist_ok=True)
    points, comparisons = compare_dc(result['dc_valid'], target, baseline)
    plan = ['识别文件和记录 SHA256', '检查必需字段、单位定义和条件']
    if 'dc' in result['inventory']['capabilities']:
        plan.append('计算工作点并按来源、温度、驱动和光功率测量范围匹配基准')
    if 'bandwidth' in result['inventory']['capabilities']:
        plan.append('归一化频率响应并寻找半功率交点，缺失交点时停止推算')
    plan.append('导出图表、数据来源记录和复核清单')
    dump_json(out / 'audit.json', result)
    result.update(task=task, target_J_A_cm2=target, baseline=baseline, working_points=points, comparisons=comparisons, plan=plan)
    if plots:
        from plotting import make_plots
        images = make_plots(result, out, missing_origin)
    else:
        images = []
    result['figures'] = images
    dump_json(out / 'results.json', result)
    with (out / 'processed_dc.csv').open('w', encoding='utf-8-sig', newline='') as f:
        fields = DC_FIELDS + ['_row', 'J_A_cm2', 'WPE_percent', 'EQE_narrowband_percent', 'power_density_W_cm2']
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore'); writer.writeheader(); writer.writerows(result['dc_valid'])
    trace = {'version': VERSION, 'executor': 'deterministic_tools', 'note': '这是程序运行记录；自然语言决策由宿主 Codex 完成，不伪造模型思维链',
        'utc': datetime.now(timezone.utc).isoformat(), 'events': [{'tool': 'inspect', 'result': result['inventory']},
        {'tool': 'audit', 'dc_valid': len(result['dc_valid']), 'dc_issues': len(result['dc_issues'])},
        {'tool': 'compare_dc', 'target_J_A_cm2': target, 'baseline': baseline, 'comparisons': comparisons},
        {'tool': 'bandwidth', 'statuses': {r['trace']: r['status'] for r in result['frequency']}},
        {'tool': 'report', 'files': images + ['results.json', 'audit.json', 'processed_dc.csv', 'report.html']}]}
    dump_json(out / 'trace.json', trace)
    (out / 'report.html').write_text(render_html(result, images), encoding='utf-8')
    return {'output': str(out), 'report': str(out / 'report.html'), 'valid_dc': len(result['dc_valid']), 'issues': len(result['dc_issues']), 'frequency_statuses': {r['trace']: r['status'] for r in result['frequency']}}

def main():
    p = argparse.ArgumentParser(description='光电响应智能体的数据分析工具')
    sub = p.add_subparsers(dest='command', required=True)
    for name in ['inspect', 'audit', 'run']:
        c = sub.add_parser(name); c.add_argument('--input', required=True)
        if name == 'run':
            c.add_argument('--out', required=True); c.add_argument('--target-j', type=float, default=20.)
            c.add_argument('--baseline', default='A'); c.add_argument('--task', default='同电流密度光输出比较与调制带宽分析')
            c.add_argument('--no-plots', action='store_true')
            c.add_argument('--missing-origin', choices=['ask','install','python'], default='ask')
    args = p.parse_args()
    try:
        result = run(args.input, args.out, args.target_j, args.baseline, args.task, not args.no_plots, args.missing_origin) if args.command == 'run' else globals()[args.command](args.input)
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, OSError, ImportError, RuntimeError) as e:
        p.exit(2, f'分析未完成：{e}\n')

if __name__ == '__main__':
    main()
