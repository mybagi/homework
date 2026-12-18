# 蛋白质结构图的复现

默认命令使用项目自带的坐标与透明背景结构图，离线生成图 1 和图 2。脚本以自身位置确定项目根目录，以下命令均从项目根目录运行。

## 运行

已在 Python 3.11 下测试。绘图依赖 NumPy、SciPy、Matplotlib 和 Pillow。

```bash
python -m pip install numpy scipy matplotlib pillow
python src/structures.py
```

以下写法指定全部输入与输出，参数取值与默认值一致。

```bash
python src/structures.py --pdb data/calmodulin.pdb --ribbon assets/ribbon.png --out output/figures
```

输出目录中，`cam` 是钙调蛋白的结构与距离，`conf` 是结构预测的误差与置信度。每幅图包含 PDF、SVG、600 dpi PNG 和 950 像素宽的预览 PNG。图幅为 6.08 × 4.80 英寸。PDF 和 SVG 保留矢量文字和统计图形，晶体结构投影及距离矩阵作为图像嵌入。

脚本可自动寻找系统中文字体，也可在运行前将环境变量 `CJK_FONT` 指向已有的 Noto Sans CJK SC 字体文件。以下示例假设该字体文件放在项目根目录下的 `fonts` 文件夹。

```bash
export CJK_FONT="$PWD/fonts/NotoSansCJKsc-Regular.otf"
```

PowerShell 中使用下面的写法。

```powershell
$env:CJK_FONT = (Resolve-Path "fonts/NotoSansCJKsc-Regular.otf").Path
```

拉丁文字优先使用可用的 Arial、Liberation Sans 或 Arimo，缺少这些字体时使用 Matplotlib 自带的 DejaVu Sans。不同字体会改变字宽与行高。使用 SVG 时，查看器所用的字体也会影响文字显示。

## 图 1 的坐标与计数

结构取自 [PDB 1CLL](https://www.rcsb.org/structure/1CLL)，原始研究见 [Chattopadhyaya 等，1992](https://doi.org/10.1016/0022-2836(92)90324-D)。`--pdb` 指定该条目的 PDB 格式文件。图中区域划分、坐标范围和预期计数均针对 1CLL。

- **a** 使用 `assets/ribbon.png` 中保留透明通道的晶体结构投影。
- **b** 取 A 链第 4 至 147 位共 144 个残基的 α 碳坐标，计算每对位置的欧氏距离，单位为埃。白线标出第 65 至 92 位中央螺旋的两端。
- **c** 排除自身配对，每对只统计一次。第 4 至 64 位内部、第 93 至 147 位内部及这两个区域之间依次含 1830、1485、3355 对，距离中位数为 15.8、14.2、43.8 Å。轮廓采用带宽为 1 Å 的高斯核密度估计，截取到实际观测范围，每组分别归一至相同最大宽度。圆点和粗线标出中位数与四分位区间。
- **d** 包括中央螺旋在内的全部 10 296 对残基，按编号差每 3 个间隔和空间距离每 2 Å 分箱。色标表示频数，使用对数刻度。编号差为 40 的 104 对残基距离约为 6.83 至 50.74 Å。

## 图 2 的文献数据

`structures.py` 的 `conf` 函数使用已发表的汇总值。脚本直接绘制这些结果，无需下载模型或运行结构预测。

- **a** [Jumper 等，2021，图 1a](https://doi.org/10.1038/s41586-021-03819-2) 报告了 CASP14 的 87 个结构域在 95% 残基覆盖率下的主链 α 碳均方根偏差。图中点和误差线分别为中位数及原文以 1 万次重抽样估计的 95% 置信区间。
- **b** [Tunyasuvunakool 等，2021](https://doi.org/10.1038/s41586-021-03828-1) 报告的人类蛋白质组高置信度及以上占比为 58%，其中极高置信度占全部残基的 36%。按原文取整结果，三段分别为 36%、22%、42%。[Terwilliger 等，2024](https://doi.org/10.1038/s41592-023-02087-4) 的晶体结构样本中各段占比为 86%、10%、2%、2%，将中间两段合并后为 86%、12%、2%。
- **c、d** 取自 Terwilliger 等表 1。按局部置信度分组后，分别绘制残基坐标偏差的中位数及各组偏差超过 2 Å 的比例。

## 可选的晶体结构重绘

仅在需要重绘面板 a 时使用 `ribbon.py`。在能导入 `pymol2` 的 PyMOL 环境中运行第一条命令，再回到常规绘图环境运行第二条命令。原始素材会保留在 `assets` 中。

```bash
python src/ribbon.py --pdb data/calmodulin.pdb --out output/figures/ribbon.png
python src/structures.py --ribbon output/figures/ribbon.png
```

重绘输出为 2900 × 1730 像素的透明背景 PNG。PyMOL 版本与渲染环境可能影响像素细节。数值面板始终从原始坐标与论文报告的统计数据生成。
