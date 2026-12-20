# 数据字段与计算约定

目录内可只有 dc.csv 或 frequency.csv，也可同时存在。编码 UTF-8，允许 BOM。空白是缺失，零是数值，两者不混用。脚本只分析规范 CSV；ATLAS、Origin、Excel 等原始文件由宿主先导出并建立映射。

## 数据性质

dataset.json 包含 kind（synthetic、measurement、simulation 或 mixed）、description。kind 是整套数据的来源说明；每行 source_type 决定计算分组。教学模拟的测量数据仍以 source_type=measurement 演示分组，但必须在 dataset.json 标为 synthetic。

## 直流表 dc.csv

|字段|定义|
|---|---|
|id|全表唯一记录号，重复 ID 全部排除|
|device|匿名器件或条件组代号；同一器件条件变化会分组|
|source_type|measurement 或 simulation|
|current_mA|实际电流，mA；本版正向发光分析要求 >0|
|area_mm2|电流密度使用的有效面积，mm²，必须 >0|
|voltage_V|实际端电压，V，必须 >0|
|power_mW|指定口径下的外部输出光功率，mW，允许为零|
|wavelength_nm|窄带光子能量近似所用波长，nm|
|temperature_C|实际测试或模型温度，°C|
|drive|驱动条件标识，如 CW；脉冲需在标识或附表中包含占空比和脉宽|
|optical_scope|光功率采集口径，如 calibrated_total；不同标识不自动比较|
|converged|simulation 必须 true；false 排除；measurement 可 na|
|source|匿名原始文件和行号，或教学数据生成位置|

J[A/cm²] = 0.1 × I[mA] / A[mm²]。
WPE[%] = 100 × P[mW] / (I[mA] × V[V])。
EQE窄带近似[%] = 100 × P[mW] × λ[nm] / (1239.8419843320026 × I[mA])。
光功率密度[W/cm²] = 0.1 × P[mW] / A[mm²]。

EQE 公式来自光子通量与注入电子通量之比，常数 hc/q 使用 SI 定义值换算。宽带发光应使用 ∫Pλ λ/(hc)dλ，不能把本近似当作谱积分。光功率必须对应外部光输出，不能直接用体积复合率替代。

比较时严格匹配 source_type、temperature_C、drive、optical_scope。目标 J 处若无实测点，在相邻点之间线性插值每个所报指标，输出边界与来源；这不表示独立测得该值，也不外推。重复 J 默认停下，避免把重复测量误当作扫描点。

## 频响表 frequency.csv

|字段|定义|
|---|---|
|trace|一条频响曲线的唯一标识|
|device|器件代号|
|source_type|measurement 或 simulation|
|bias_current_mA、area_mm2|偏置电流和有效面积，必须为正|
|temperature_C、drive|整条扫描的恒定条件|
|response_kind|amplitude、power 或 db|
|reference_is_low_frequency|true 表示采集者已确认最低频点属于低频平台，否则 false|
|frequency_Hz|正且唯一的频率点|
|response|线性幅值、线性功率响应或 dB，整条曲线保持同一类型|
|source|原始文件与行号|

同 trace 的元数据必须一致；可无序输入，分析前按频率排序。线性响应必须大于零；零响应应先核查噪声底。

幅值响应相对最低频率使用 20log10(r/r0)，功率响应使用 10log10(r/r0)，dB 输入减去首频点 dB。阈值使用精确半功率定义 −10log10(2)≈−3.0102999566 dB。常见的 −3 dB 为近似，本包不混用两者。

首个向下交点在 log10(f) 与 dB 坐标中线性插值：f*=f1(f2/f1)^((阈值−y1)/(y2−y1))。报告相邻两频率和 CSV 行号。非单调、多个交点或稀疏采样给出复核提示。reference_is_low_frequency=false 时状态为 relative_only；无交点为 no_crossing，不输出假带宽。

## 局限

不自动执行 TCAD 求解，不自动识别所有专有格式，不对接仪器，不完成机理拟合。频响 CSV 是已通过采集端检查的导出数据；仿真频响需要采集端另附收敛记录。严格条件匹配可能保守拒绝可接受的小温差，需研究者事先设定并记录容差后扩展工具。本版不支持重复测量统计聚合。
