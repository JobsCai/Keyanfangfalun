# 绘图软件与模板

绘图入口为 scripts/plotting.py。先检查 Windows 安装记录和 COM 注册信息、ORIGIN_EXE 环境变量或 PATH，验证可执行文件存在。已安装 Origin 时总是优先调用 Origin；不将安装检测失败、未选择软件与自动化调用失败混为一种状态。

未安装 Origin 时：
- 交互终端显示两个选项，1 打开 Origin 官方下载页，2 仅用 Python。
- 无交互终端需要智能体先在聊天中询问使用者，再传入 `--missing-origin install` 或 `--missing-origin python`。未选择时停止绘图。
- 选择安装会打开 https://www.originlab.com/demodownload.aspx ，安装和许可配置完成后用新输出目录重新运行。
- 选择 Python 后使用 matplotlib。不要模拟同意或伪造安装检测结果。

assets/bandwidth.otpu 是用户原模板的逐字节副本。Origin 路径实际加载此文件并保存 plots.opju。Python 不解析 otpu，读取 template_style.json 中由 Origin 读取的样式参数：Arial；标题26磅加粗、刻度24磅加粗、图例14磅；坐标轴和曲线3磅；实心方形数据点9磅；白底、向内刻度、无网格；页面约10.722×8.208英寸，保留图层相对位置。多曲线颜色统一记录在配置中。

图形内容随任务调整：本论文图 5 的外量子效率复现只绘制实验、仿真两条平滑曲线，不加入带宽参考线；图题说明器件颜色，蓝线表示实验，红线表示仿真。频率响应任务才使用 −10log10(2) dB 参考线。两种绘图软件的文字渲染和自动刻度可能不同，不宣称逐像素一致。

输出 PNG、PDF、SVG。plotting.json 记录软件、模板SHA256和参考线设置。每次运行使用空目录。Origin 自动化创建单独的进程，不附加到使用者已打开的工程。
