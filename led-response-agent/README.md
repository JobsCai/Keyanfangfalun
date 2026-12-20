# led-response-agent · 量子点发光二极管数据分析智能体

**简体中文** · [English](./README.en.md)

给定一篇量子点发光二极管论文，如何比较同一器件在相同电压下的实验和仿真外量子效率（EQE）？本项目用 Codex 理解分析任务，用 Python 提取、拟合和比较曲线，并可调用 Origin 绘制可编辑图件。

随包案例复现 Jung 等人论文图 5b 和 5d。下载后可直接运行，无需自行寻找论文或准备实验数据。

## 核心功能

- **选择数据来源**：优先核对补充材料和原始数据。仅有论文图像时，检查图例与坐标，保留数字化点的像素位置。
- **比较曲线**：分别拟合实验和仿真曲线，在共同电压区间按 0.1 V 配对，计算平均绝对误差（MAE）和均方根误差（RMSE）。
- **保存结果**：输出 CSV 和 JSON，可用 Origin 模板生成可编辑工程及 PDF、SVG、PNG 图件。
- **分析其他器件数据**：支持直流工作点、同电流密度光输出比较及调制带宽分析，字段见[数据格式](./references/schema.md)。

## 快速运行论文案例

在 GitHub 选择 **Code → Download ZIP** 并解压。进入直接包含 `SKILL.md` 和 `requirements.txt` 的目录，使用 **Python 3.10 或更高版本**。建议使用独立虚拟环境。

以下命令只提取数据和计算误差，无需 Codex 或 Origin。若系统使用 `python3`，请替换命令中的 `python`。

```sh
python -m pip install -r requirements.txt
python scripts/digitize_figure5.py --paper assets/benchmark_paper.pdf --out results --no-plots
```

打开 `results/digitization_results.json` 检查结果。每次运行需指定新的或空的输出目录。

| 器件 | 比较区间 | 比较点数 | MAE（百分点） | RMSE（百分点） |
| --- | ---: | ---: | ---: | ---: |
| 红色 | 1.5–5.9 V | 45 | 0.491 | 0.679 |
| 绿色 | 2.2–7.5 V | 54 | 0.331 | 0.426 |
| 蓝色 | 4.0–7.8 V | 39 | 0.042 | 0.056 |

这些结果来自论文图像的数值重建。脚本没有重新求解电荷输运模型，误差反映已发表曲线的差异，不能据此判断模型的独立预测能力。

## 安装到 Codex

如需用自然语言发起任务，在安装 Python 依赖后选择以下**一种**方式。

**手动安装（跨平台）**：将解压后的技能文件夹重命名为 `led-response-agent`，复制到用户主目录下的 `.agents/skills/`。确认最终路径为 `.agents/skills/led-response-agent/SKILL.md`。仅用于当前项目时，可改放在项目根目录的 `.agents/skills/` 下。

**Windows 安装脚本**：在项目根目录打开 PowerShell，执行

```powershell
.\install_skill.ps1
```

脚本安装到 `$CODEX_HOME/skills/led-response-agent`，未设置该变量时使用用户主目录下的 `.codex/skills/led-response-agent`。如已有同名目录，脚本会停止并保留原文件。

在 Codex 新建对话，输入 `$led-response-agent`。若未显示，重启 Codex 并核对[技能安装位置](https://developers.openai.com/codex/skills/)。请确保 Codex 使用的 Python 环境也能导入上述依赖。

## 使用示例

**复现随包论文**

> $led-response-agent 请使用随包论文，提取图 5b 和图 5d 中红、绿、蓝三种器件的 EQE 曲线。只比较共同电压区间，计算 MAE 和 RMSE，保存拟合数据，并说明哪一段偏差最大。

**分析新论文**

> $led-response-agent 请先检查我上传的论文、补充材料和两个 CSV 文件，核对器件、单位和电压范围。优先用原始数据。若必须从图像取点，请先说明坐标标定依据。

图像提取脚本的像素坐标只适用于随包论文的指定版面。**处理其他论文需重新识别子图、标定坐标并适配提取脚本。** 同一案例若有原始数据，可同时传入 `--experiment-data` 和 `--simulation-data`，两张 CSV 均需包含 `color,voltage_V,EQE_percent`，颜色值为 `red`、`green` 或 `blue`。

## 绘图与结果复核

Windows 用户可双击 [run_demo.cmd](./run_demo.cmd)，程序在 `runs/` 下创建独立目录。已安装 Origin 时优先使用随包模板。没有 Origin 时，可在提示中选择 Python，或直接执行

```sh
python scripts/digitize_figure5.py --paper assets/benchmark_paper.pdf --out figures --missing-origin python
```

`--missing-origin python` 仅在未检测到 Origin 时生效。Python 绘图还需要 Arial 字体。详见[绘图设置](./references/plotting.md)。

- `digitized_eqe.csv`：检查原图位置与换算后的电压、效率。
- `fitted_eqe.csv`：按器件颜色、数据来源和电压复算差值。
- `digitization_results.json`：查看数据来源、标定参数、误差及限制。
- `plots.opju`：使用 Origin 绘图时生成，包含工作表和曲线。

开发者可运行 `python -m unittest discover -s tests -v`。示例目录中的通用 CSV 为合成测试数据，与论文数据分开使用。

## 论文来源

S.-M. Jung et al. [Modelling charge transport and electro-optical characteristics of quantum dot light-emitting diodes](https://doi.org/10.1038/s41524-021-00591-9). *npj Computational Materials* **7**, 122 (2021).

[随包论文 PDF](./assets/benchmark_paper.pdf) 保持原样。© The Author(s) 2021，依据 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 提供，另有标注的第三方材料除外。程序生成的数字化数据和重绘曲线为衍生结果。此处许可说明仅针对论文。

