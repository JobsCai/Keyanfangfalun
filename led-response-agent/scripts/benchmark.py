"""Recheck numeric statements in Jung et al. (2021), Figure 5 text.

This is a literature benchmark, not a rerun of the article's device model.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

PAPER_DOI = "10.1038/s41524-021-00591-9"
COLORS = ("red", "green", "blue")
DATA = {
    "red": {"voltage_V": 6.0, "measured_luminance_cd_m2": 31230,
            "simulated_luminance_cd_m2": 25867, "measured_threshold_V": 1.8,
            "simulated_threshold_V": 1.6, "measured_peak_EQE_percent": 10.5,
            "simulated_peak_EQE_percent": 10.5, "measured_peak_voltage_V": 4.0,
            "simulated_peak_voltage_V": 3.6, "measured_EQE_at_voltage_percent": 10.0,
            "simulated_EQE_at_voltage_percent": 9.1, "wavelength_nm": 628},
    "green": {"voltage_V": 7.6, "measured_luminance_cd_m2": 79520,
              "simulated_luminance_cd_m2": 72905, "measured_threshold_V": 2.2,
              "simulated_threshold_V": 2.2, "measured_peak_EQE_percent": 7.7,
              "simulated_peak_EQE_percent": 7.7, "measured_peak_voltage_V": 3.8,
              "simulated_peak_voltage_V": 3.8, "measured_EQE_at_voltage_percent": 6.5,
              "simulated_EQE_at_voltage_percent": 5.6, "wavelength_nm": 545},
    "blue": {"voltage_V": 8.0, "measured_luminance_cd_m2": 1423,
             "simulated_luminance_cd_m2": 1633, "measured_threshold_V": 4.0,
             "simulated_threshold_V": 4.1, "measured_peak_EQE_percent": 1.6,
             "simulated_peak_EQE_percent": 1.5, "measured_peak_voltage_V": 5.4,
             "simulated_peak_voltage_V": 5.6, "measured_EQE_at_voltage_percent": 1.2,
             "simulated_EQE_at_voltage_percent": 1.2, "wavelength_nm": 465},
}


def verify_paper(path: Path) -> dict:
    try:
        import fitz
    except ImportError as exc:
        raise RuntimeError("阅读论文 PDF 需要 PyMuPDF：python -m pip install pymupdf") from exc
    pdf = fitz.open(path)
    title = pdf.metadata.get("title", "")
    if "Modelling charge transport and electro-optical characteristics of quantum dot light-emitting diodes" not in title:
        raise ValueError("所选 PDF 不是指定的 Jung 等人量子点发光二极管论文")
    all_text = " ".join(page.get_text() for page in pdf)
    if PAPER_DOI not in all_text or "Table 1." not in all_text or "Fig. 5" not in all_text:
        raise ValueError("PDF 缺少预期 DOI、图 5 或表 1，无法核对文献来源")
    page6, page7 = pdf[5].get_text(), pdf[6].get_text()
    expected = ((page6, ("31,230", "79,520", "1423", "10.0%", "6.5%", "1.2%")),
                (page7, ("25,867", "72,905", "1633", "9.1%", "5.6%", "1.2%")))
    for page_text, values in expected:
        if any(value not in page_text for value in values):
            raise ValueError("PDF 正文与已核对的图 5 数值不一致，停止分析")
    return {"title": title, "doi": PAPER_DOI, "pages": len(pdf),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def calculate() -> list[dict]:
    rows = []
    for color in COLORS:
        x = DATA[color]
        rows.append({"color": color, **x,
            "luminance_difference_cd_m2": x["simulated_luminance_cd_m2"] - x["measured_luminance_cd_m2"],
            "luminance_relative_difference_percent": 100 * (x["simulated_luminance_cd_m2"] / x["measured_luminance_cd_m2"] - 1),
            "EQE_difference_percentage_points": x["simulated_EQE_at_voltage_percent"] - x["measured_EQE_at_voltage_percent"],
            "threshold_difference_V": x["simulated_threshold_V"] - x["measured_threshold_V"],
            "peak_voltage_difference_V": x["simulated_peak_voltage_V"] - x["measured_peak_voltage_V"],
            "source": {"measured": "paper page 6, Figure 5a-b text", "simulated": "paper page 7, Figure 5c-d text", "wavelength": "paper page 7, Figure 5 caption"}})
    return rows


def run(paper: Path, out: Path) -> dict:
    if out.exists() and any(out.iterdir()):
        raise FileExistsError("输出目录非空，请指定新目录以保留旧结果")
    source = verify_paper(paper)
    rows = calculate()
    out.mkdir(parents=True, exist_ok=True)
    result = {"kind": "published_text_benchmark", "paper": source,
        "scope": "仅复核论文正文明确报告的数值；未提取图 5 的完整数据点，未重算电荷输运模型。",
        "comparison": "仿真值减实测值；亮度相对偏差以对应实测值为分母。三种颜色的亮度分别在 6.0、7.6、8.0 V 比较。",
        "rows": rows, "limitations": [
            "论文表 1 参数经过调整以拟合实验曲线，不能把此比较当作独立预测验证。",
            "PDF 未提供完整原始数值序列，不能计算整条曲线的误差、置信区间或频率响应带宽。",
            "亮度 cd/m² 不是光输出功率 mW；缺少相应光谱和电流等信息，不能从亮度反推电光转换效率。"]}
    (out / "benchmark_results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    with (out / "benchmark_table.csv").open("w", newline="", encoding="utf-8-sig") as f:
        fields = [k for k in rows[0] if k != "source"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row[k] for k in fields})
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--paper", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    print(json.dumps(run(args.paper, args.out), ensure_ascii=False, indent=2))
