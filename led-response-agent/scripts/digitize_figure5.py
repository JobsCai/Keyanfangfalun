"""Digitize and fit EQE curves in Figure 5b,d of the bundled benchmark paper.

Pixel calibration is specific to the 1975 x 1126 image embedded in this PDF.
The output is image-derived, not the authors' underlying numerical dataset.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

import fitz
import numpy as np
from PIL import Image
from scipy.interpolate import UnivariateSpline

from benchmark import verify_paper

AXES = {
    'experiment': {'panel': '5b', 'x0': 826, 'x1': 1338, 'y0': 40, 'y1': 452, 'curve_y_min': 155},
    'simulation': {'panel': '5d', 'x0': 823, 'x1': 1334, 'y0': 617, 'y1': 1029, 'curve_y_min': 735},
}
COLORS = ('red', 'green', 'blue')


def extract_figure_image(paper: Path) -> Image.Image:
    pdf = fitz.open(paper)
    for entry in pdf[6].get_images(full=True):
        image = pdf.extract_image(entry[0])
        if (image['width'], image['height']) == (1975, 1126):
            from io import BytesIO
            return Image.open(BytesIO(image['image'])).convert('RGB')
    raise ValueError('论文第 7 页未找到预期尺寸的图 5，不能沿用像素标定')


def color_mask(rgb: np.ndarray, color: str) -> np.ndarray:
    r, g, b = [rgb[:, :, i].astype(float) for i in range(3)]
    if color == 'red':
        return (r > 120) & (r > 1.7 * g) & (r > 1.7 * b)
    if color == 'green':
        return (g > 55) & (g > 1.35 * r) & (g > 1.25 * b)
    if color == 'blue':
        return (b > 100) & (b > 1.65 * r) & (b > 1.45 * g)
    raise ValueError(color)


def digitize(image: Image.Image, source: str, color: str) -> list[dict]:
    cfg = AXES[source]
    pixels = np.asarray(image)
    mask = color_mask(pixels, color)
    rows = []
    for x in range(cfg['x0'] + 3, cfg['x1'] - 3, 4):
        ys, xs = np.where(mask[cfg['curve_y_min']:cfg['y1'] - 2, x - 2:x + 3])
        if len(ys) < 3:
            continue
        py = float(np.median(ys) + cfg['curve_y_min'])
        px = float(np.median(xs) + x - 2)
        voltage = 8 * (px - cfg['x0']) / (cfg['x1'] - cfg['x0'])
        eqe = 15 * (cfg['y1'] - py) / (cfg['y1'] - cfg['y0'])
        if 0 <= voltage <= 8 and 0 <= eqe <= 15:
            rows.append({'panel': cfg['panel'], 'source_type': source, 'color': color,
                         'pixel_x': px, 'pixel_y': py, 'voltage_V': voltage, 'EQE_percent': eqe})
    if len(rows) < 25:
        raise ValueError(f'{cfg["panel"]} {color} 曲线仅提取 {len(rows)} 个点，请检查图像和颜色阈值')
    return rows


def smooth_curve(rows: list[dict]) -> dict:
    x = np.array([r['voltage_V'] for r in rows])
    y = np.array([r['EQE_percent'] for r in rows])
    order = np.argsort(x)
    x, y = x[order], y[order]
    unique = np.r_[True, np.diff(x) > 1e-8]
    x, y = x[unique], y[unique]
    # 0.07 percentage points is approximately two pixels on the EQE axis.
    spline = UnivariateSpline(x, y, s=len(x) * 0.07**2, k=3)
    grid = np.arange(np.ceil(x[0] * 20) / 20, np.floor(x[-1] * 20) / 20 + 1e-9, 0.05)
    fitted = np.maximum(spline(grid), 0)
    return {'x': grid, 'y': fitted, 'spline': spline,
            'digitized_points': len(x), 'fit_residual_rms_percentage_points': float(np.sqrt(np.mean((spline(x) - y) ** 2)))}


def read_provided_csv(path: Path, source_type: str) -> list[dict]:
    rows = []
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        required = {'color', 'voltage_V', 'EQE_percent'}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError(f'{path.name} 需要列 color, voltage_V, EQE_percent')
        for number, row in enumerate(reader, 2):
            color = row['color'].strip().lower()
            if color not in COLORS:
                raise ValueError(f'{path.name}:{number} color 仅支持 red, green, blue')
            try:
                voltage, eqe = float(row['voltage_V']), float(row['EQE_percent'])
            except (TypeError, ValueError) as exc:
                raise ValueError(f'{path.name}:{number} 电压或外量子效率不是数值') from exc
            if not np.isfinite(voltage) or not np.isfinite(eqe) or voltage < 0 or not 0 <= eqe <= 100:
                raise ValueError(f'{path.name}:{number} 数值超出有效范围')
            rows.append({'panel': 'provided', 'source_type': source_type, 'color': color,
                         'pixel_x': '', 'pixel_y': '', 'voltage_V': voltage, 'EQE_percent': eqe})
    return rows


def run(paper: Path, out: Path, plots: bool = True, experiment_data: Path | None = None,
        simulation_data: Path | None = None, supplement: Path | None = None,
        missing_origin: str = 'ask') -> dict:
    paper, out = paper.resolve(), out.resolve()
    if bool(experiment_data) != bool(simulation_data):
        raise ValueError('实测与仿真原始数据须同时提供；缺少一方时先核对输入来源')
    if out.exists() and any(out.iterdir()):
        raise FileExistsError('输出目录非空，请指定新目录')
    source = verify_paper(paper)
    out.mkdir(parents=True, exist_ok=True)
    digitized = []
    curves = {}
    if experiment_data:
        input_mode = 'provided_csv'
        source_files = {'experiment': str(experiment_data.resolve()), 'simulation': str(simulation_data.resolve())}
        for origin, path in [('experiment', experiment_data), ('simulation', simulation_data)]:
            digitized.extend(read_provided_csv(path.resolve(), origin))
        active_colors = sorted({r['color'] for r in digitized})
        for color in active_colors:
            for origin in AXES:
                rows = [r for r in digitized if r['color'] == color and r['source_type'] == origin]
                if len(rows) < 4:
                    raise ValueError(f'{color} 的 {origin} 数据至少需要 4 个点')
                curves[(origin, color)] = smooth_curve(rows)
    else:
        input_mode = 'paper_image'
        source_files = {'figure': 'paper page 7, Figure 5b and 5d'}
        image = extract_figure_image(paper)
        image.save(out / 'source_figure5.png')
        active_colors = list(COLORS)
        for origin in AXES:
            for color in active_colors:
                rows = digitize(image, origin, color)
                digitized.extend(rows)
                curves[(origin, color)] = smooth_curve(rows)
    with (out / 'digitized_eqe.csv').open('w', newline='', encoding='utf-8-sig') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(digitized[0]))
        writer.writeheader()
        writer.writerows(digitized)

    fits = []
    comparison = []
    specs = []
    for color in active_colors:
        measured, simulated = curves[('experiment', color)], curves[('simulation', color)]
        lo = max(measured['x'][0], simulated['x'][0])
        hi = min(measured['x'][-1], simulated['x'][-1])
        grid = np.arange(np.ceil(lo * 10) / 10, np.floor(hi * 10) / 10 + 1e-9, 0.1)
        ym, ys = measured['spline'](grid), simulated['spline'](grid)
        delta = ys - ym
        comparison.append({'color': color, 'voltage_min_V': float(grid[0]), 'voltage_max_V': float(grid[-1]),
            'grid_step_V': 0.1, 'matched_points': len(grid),
            'MAE_percentage_points': float(np.mean(np.abs(delta))),
            'RMSE_percentage_points': float(np.sqrt(np.mean(delta**2))),
            'max_absolute_difference_percentage_points': float(np.max(np.abs(delta))),
            'measured_digitized_points': measured['digitized_points'],
            'simulated_digitized_points': simulated['digitized_points']})
        for origin in AXES:
            curve = curves[(origin, color)]
            for x, y in zip(curve['x'], curve['y']):
                fits.append({'color': color, 'source_type': origin, 'voltage_V': float(x), 'fitted_EQE_percent': float(y)})
        specs.append({'name': color + '_eqe', 'xlabel': 'Voltage (V)', 'ylabel': 'EQE (%)',
                      'reference': None, 'plot_type': 200, 'show_legend': False, 'curves': [
                          {'label': 'Experiment', 'x': grid.tolist(), 'y': ym.tolist()},
                          {'label': 'Simulation', 'x': grid.tolist(), 'y': ys.tolist()}]})
    with (out / 'fitted_eqe.csv').open('w', newline='', encoding='utf-8-sig') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(fits[0]))
        writer.writeheader()
        writer.writerows(fits)
    result = {'kind': 'eqe_curve_fit', 'input_mode': input_mode, 'paper': source, 'figure': 'Figure 5b and 5d',
        'source_files': source_files,
        'supplement': {'path': str(supplement.resolve()), 'sha256': hashlib.sha256(supplement.read_bytes()).hexdigest()} if supplement else None,
        'source_image_sha256': hashlib.sha256((out / 'source_figure5.png').read_bytes()).hexdigest() if input_mode == 'paper_image' else None,
        'axes_calibration': AXES if input_mode == 'paper_image' else None,
        'method': ('按曲线颜色分割像素；由图像坐标换算电压和外量子效率；' if input_mode == 'paper_image' else '读取用户提供的实测与仿真 CSV；') + '对数据点作三次平滑样条拟合。',
        'comparison': comparison,
        'limits': (["结果来自已发表的栅格图像，受线宽、标记和坐标轴标定影响，不等于作者的原始数据。"] if input_mode == 'paper_image' else []) + [
                   '拟合为数值重建，不是电荷输运物理模型的重新求解。',
                   'RMSE 是仿真拟合曲线与实验拟合曲线之差，不是实验重复测量的不确定度。']}
    if plots:
        from plotting import DOWNLOAD, SelectionRequired, choose_backend, detect_origin, render_origin, render_python
        backend = choose_backend(detect_origin(), missing_origin)
        if backend == 'install':
            import webbrowser
            webbrowser.open(DOWNLOAD)
            raise SelectionRequired('已打开 Origin 官方下载页。请安装后重新运行；没有自动改用 Python。')
        result['plotting_backend'] = backend
        result['plot_files'] = render_origin(specs, out) if backend == 'origin' else render_python(specs, out)
    (out / 'digitization_results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    return result


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--paper', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--no-plots', action='store_true')
    ap.add_argument('--experiment-data', type=Path)
    ap.add_argument('--simulation-data', type=Path)
    ap.add_argument('--supplement', type=Path)
    ap.add_argument('--missing-origin', choices=('ask', 'install', 'python'), default='ask')
    args = ap.parse_args()
    print(json.dumps(run(args.paper, args.out, not args.no_plots,
                         args.experiment_data, args.simulation_data, args.supplement,
                         args.missing_origin), ensure_ascii=False, indent=2))
