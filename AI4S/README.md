# 科学智能在计算生物学与生物信息学中的应用综述

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mybagi/homework/blob/main/AI4S/notebooks/AI4S_quickstart.ipynb)

复现综述中的结构距离统计、模型排名、单细胞分项得分和空间转录组配对比较。运行后得到 6 幅四联图、JSON 核验结果和可下载的压缩包。计算使用论文报告的坐标与汇总分数，无需下载预训练权重或申请 GPU。

![钙调蛋白的序列间隔与空间距离](assets/fig1.png)

## 在 Colab 运行

点击上方按钮，使用 CPU 运行时依次执行全部单元。首个单元读取本仓库，第二个单元下载两份期刊工作簿，核对文件摘要，复算结果并生成组图。最后两个单元预览并检查压缩包。启用 `DOWNLOAD` 可保存到本地。无需挂载云端硬盘。

## 项目结构

```text
AI4S/
├── assets/                  图 1 预览、晶体构象与中文字体
├── bibliography/            原刊 BibTeX 题录、排版样式与编译脚本
├── data/                    1CLL 坐标、模型得分与来源
├── notebooks/
│   └── AI4S_quickstart.ipynb
├── src/
│   ├── prepare_data.py      从出版社工作簿提取所需统计量
│   ├── verify.py            核对数值、缺失值与样本配对
│   ├── structures.py        图 1、2
│   ├── genome.py            图 3
│   ├── cell.py              图 4
│   ├── spatial.py           图 5、6
│   ├── ribbon.py            可选的 PyMOL 重绘
│   └── reproduce.py         一次运行和打包
└── requirements.txt
```

## 本地复现

推荐在独立的 Python 3.11 或 3.12 环境运行。以下命令从仓库克隆开始。

```sh
git clone --depth 1 https://github.com/mybagi/homework.git
cd homework/AI4S
python -m pip install -r requirements.txt
python src/reproduce.py
```

首次运行需要访问期刊网站。若下载受限，可以按[来源与离线准备说明](data/SOURCES.md)准备两份工作簿。已生成精简表后，数值复算和绘图都可离线运行。重新下载时使用 `python src/reproduce.py --refresh-data`。

## 复算与检查

| 结果 | 核查内容 |
|---|---|
| 图 1 和图 2 | 检查 1CLL 链 A 的 144 个残基，逐对计算距离。盲测置信区间取自原论文。 |
| 图 3 | 只比较两类任务都报告的 11 种配置，单独计算各任务名次。 |
| 图 4 和表 10 | 按方法与数据集读取三项分数，复算四个综合得分，区分随机初始化和简单基线。 |
| 图 5 | 按基因配对两种方法的 1000 个相关系数。比较八种方法的名次时使用 997 个共同有效基因。 |
| 图 6 和表 13 | 检查 45 组数据中的 40 组完整记录，逐项统计哪一种方法领先。 |

`output/checks.json` 包含输入散列和数值结果。`output/figures.json` 记录环境版本及成图散列。每幅图均有 PDF、SVG、600 dpi PNG 和预览文件。结果打包为 `output/AI4S_results.zip`。不同系统上的字体渲染可能略有差异，可用数值结果检查复现情况。

## 文献

[references.bib](bibliography/references.bib) 含 53 篇期刊论文的完整原始题录。用安装了 BibTeX 的环境运行以下命令，可按首次引用顺序编译为 `references.bbl` 与 `render.json`。该步骤独立于绘图流程。

```sh
python bibliography/compile_refs.py
```

## 来源与署名

- [结构数据和置信度](data/STRUCTURE.md)给出了原始论文和可选的构象重绘步骤。
- [Feng 等的评测论文](https://doi.org/10.1038/s41467-025-65823-8)表 5、6 提供了 `data/genome.csv` 中的模型分数。表中配置按两项任务的交集选择。
- [工作簿来源](data/SOURCES.md)列出了单细胞与空间转录组的原始文件、出处和校验方式。
- `assets/FigureSans.ttf` 是 Noto Sans SC 的静态子集，仅包含本项目绘图所需字符，已更名为 Figure Sans SC。[字体许可](assets/OFL.txt)随附。若扩充图内文字，可以用环境变量 `CJK_FONT` 指向完整中文字体文件。
