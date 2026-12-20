# Research Data Agent · 科研数据分析智能体

**简体中文**　|　[English](./README.en.md)

Research Data Agent 是面向不同研究方向的 Codex 技能。你可以直接描述研究问题，提供自己的数据、图表或研究方案，让智能体协助制定采集计划、检查数据质量、比较结果并生成图表和分析报告。

还没有数据时，可以先让它设计采集表。已有数据时，可以从一个具体问题开始，例如“两组结果能直接比较吗？”或“哪些记录影响了结论？”

## 让 AI 助手从 GitHub 安装

把下面这段话复制到 **Codex 对话框**，发送后由内置的技能安装器下载并安装。

```text
$skill-installer 请从 https://github.com/JobsCai/Keyanfangfalun/tree/main/research-data-agent 为当前用户安装 research-data-agent。安装后检查 SKILL.md 和 scripts/compare.py 是否齐全。如果已经安装，请保留现有版本并告诉我安装位置。
```

安装完成后，新建对话，发送下面这条指令即可试用。如果技能列表中没有出现该名称，请重启 Codex。

```text
$research-data-agent 我要在多个时间点重复观测同一批样本。请设计一份空白数据采集表，标明单位，并给出检查重复记录的规则。
```

制定采集计划无需额外安装软件。可选的数值复核工具使用 Python 3.10 或更高版本的标准库。

<details>
<summary>离线环境下的手动安装方式</summary>

在可联网的设备上下载[仓库压缩包](https://github.com/JobsCai/Keyanfangfalun/archive/refs/heads/main.zip)。解压后，将内层的 [research-data-agent](./research-data-agent/) 文件夹复制到用户主目录或项目根目录下的 `.agents/skills/`。确认最终路径以 `.agents/skills/research-data-agent/SKILL.md` 结尾。

</details>

## 主要功能

| 研究任务 | 智能体可以做什么 | 可交付的结果 |
| --- | --- | --- |
| 设计数据采集方案 | 明确观测对象、分组、变量、单位和采样规则 | 空白采集表、字段说明、检查规则 |
| 整理多份数据 | 核对列名、单位和匹配条件，标记缺失、重复和异常记录 | 整理后的数据、异常清单 |
| 从图表提取数据 | 识别图例与坐标刻度，标定可读曲线，回查关键点 | 带来源的估算值和标定说明 |
| 对比与拟合 | 匹配可比较的记录，计算差异，按研究问题选择拟合方法 | 对比数据、误差指标、拟合结果 |
| 绘图与复核 | 按目标格式绘图，记录数据来源、处理步骤与限制 | 图件、分析报告、复算脚本 |

## 第一次使用

添加文件或指定项目中的数据目录，然后发送下面的指令。将方括号里的内容换成自己的研究问题。

> $research-data-agent 我想了解[研究问题]。请先检查附件中的变量、单位和分组，判断哪些数据可以直接比较。保留原始文件，把有效记录、排除原因、对比图和主要结论保存到新的结果目录。

也可以只让智能体完成其中一步。

**比较两组结果**

> $research-data-agent 按样本编号匹配两份文件，检查单位和缺失值。以第一份文件为基准，计算第二份与第一份的差值，画出差异分布，并列出无法匹配的记录。

**提取曲线**

> $research-data-agent 我只有一张曲线图。请先判断横纵轴是否使用对数刻度，提取可辨认的数据点，叠加到原图上核对，并标出读数不确定的部分。

## 可选：用一条命令验证数值计算

在安装后的技能目录 `research-data-agent` 中运行以下命令。无需准备数据，程序使用内置的合成数据。

```sh
python scripts/compare.py
```

预期得到 3 对有效记录、1 条缺失记录，平均绝对误差（MAE）为 1，均方根误差（RMSE）约为 1.291。

若两列数值已经逐行配对，可直接使用自己的 UTF-8 CSV。下面的命令假设唯一编号列为 `sample`、基准列为 `before`、比较列为 `after`。请按实际列名替换，并使用尚不存在的输出目录。

```sh
python scripts/compare.py data.csv --key sample --reference before --candidate after --out results
```

工具按 `after − before` 计算差值，生成有效记录明细 `pairs.csv`、排除清单 `excluded.csv` 和指标摘要 `summary.json`。编号重复或为空时会停止，避免误配。多文件匹配、单位换算和曲线拟合由 Codex 根据任务另行处理。

## 内置 Origin 绘图模板

从 GitHub 安装时，[Origin 绘图模板](./research-data-agent/assets/bandwidth.otpu) 和[绘图参数](./research-data-agent/assets/template_style.json) 会随智能体一起下载，无需另行上传。已安装旧版的用户请更新整个技能目录。

> $research-data-agent 请用内置 Origin 模板绘制两组数据的对比曲线，按文件中的单位标注坐标轴，添加图例，并保存可编辑的 Origin 工程。

生成可编辑工程需要本机安装 Origin。没有 Origin 时，可让智能体参照内置绘图参数使用 Python 出图。

## 数据与工具要求

- 可提供 CSV、电子表格、图片、PDF 或软件导出表。能否直接读取取决于本机工具和文件质量。专有格式可先导出为通用格式。
- 图像读数属于估算值。坐标不清、单位不一致或分组依据不足时，应先核实条件再解释结果。
- 提交数据前请移除不必要的敏感信息。
