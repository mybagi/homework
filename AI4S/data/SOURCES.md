# 单细胞与空间转录组评测数据

这些工作簿用于复算表 10 和重绘图 4 至图 6。精简文件只保存论文已公开的评分、排名、方法名及必要索引，不含表达矩阵、分子序列、个人或患者记录。

## 从原始工作簿生成

在仓库根目录执行以下命令。脚本需要 Python 3.9 或更新版本及 openpyxl，已在 Python 3.11.4 和 openpyxl 3.1.5 下核验。

```sh
python -m pip install openpyxl==3.1.5
python src/prepare_data.py --out data
```

在线模式从出版社下载两份来源文件，在内存中核对 SHA-256 后提取所需数值。离线运行时，将下文列出的两份原始文件分别保存为 `originals/scores.xlsx` 与 `originals/sp2.xlsx`。原件应与输出目录分开。

```sh
python src/prepare_data.py --input-dir originals --out data
```

在线和离线模式均从两篇文章的同一版补充表读取数据。文件散列若不匹配，脚本会停止，请先核对下载内容及版本。脚本会重建输出目录下的同名精简表，其他文件保持不变。

## 来源与署名

### 单细胞图谱

Kedzierska K Z, Crawford L, Amini A P, Lu A X. Zero-shot evaluation reveals limitations of single-cell foundation models. *Genome Biology*, 2025, 26, 101. [论文与许可说明](https://doi.org/10.1186/s13059-025-03574-x) · [Additional file 1 原始工作簿](https://static-content.springer.com/esm/art%3A10.1186%2Fs13059-025-03574-x/MediaObjects/13059_2025_3574_MOESM1_ESM.xlsx)

文章采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。第三方材料如有单独权利说明，按该说明处理。精简版提取、重排并统一了原工作簿中的标签，保留全量细胞得分，去除了子样本重复估计、区间和未使用的研究条件。引用数据时请保留作者、来源、许可链接和变更说明。

工作簿内 `TableS6` 对应全量表征得分，论文网页对补充表的排序说明与文件中的实际页签存在差异。精简版 `scores.xlsx` 按第二行列名与前两列的指标、数据集名称定位记录。

| 用途 | 全量分数 | 数据范围 |
|---|---|---|
| 图 4 的细胞类型保留得分 | AvgBIO | 五个数据集各八种方法 |
| 图 4 的批次比较 | Average batch | 胰腺 16k，八种方法 |
| 表 10 的分项复算 | ASW、NMI、ARI | 外周血 12k 与 95k，八种方法 |

表 10 对每个数据集、每种方法的三项公开分数取算术平均。按 scGPT human、scVI 的次序，外周血 12k 得到 0.78、0.74，外周血 95k 得到 0.55、0.67，均与原表保留两位小数的综合得分吻合。

### 空间转录组

Li B, Zhang W, Guo C, et al. Benchmarking spatial and single-cell transcriptomics integration methods for transcript distribution prediction and cell type deconvolution. *Nature Methods*, 2022, 19, 662–670. [论文与权限说明](https://doi.org/10.1038/s41592-022-01480-9) · [Source Data Fig. 2 原始工作簿](https://static-content.springer.com/esm/art%3A10.1038%2Fs41592-022-01480-9/MediaObjects/41592_2022_1480_MOESM6_ESM.xlsx)

出版社提供原始工作簿下载。查阅的论文页面和配套工作簿中未见这份工作簿独立的开放许可。第三方数据不纳入本仓库的代码许可。复用时请引用原论文，分发数据前请核对出版方的许可条件。可只分发重建脚本，由读者从原始来源在本地生成工作簿。

精简版 `sp2.xlsx` 保留两张表。工作簿中的分子名称替换为连续整数编号，同一编号在八种方法间代表同一观测。编号按原表首个方法的顺序生成，不保留名称映射。

- `Fig. 2c` 保留 1000 个观测、八种方法、四项指标。相关系数和结构相似度越高越好，均方根误差与分布差异越低越好。前六种方法的相关系数各有 1000 项有效值，LIGER 和 stPlus 分别有 999 和 998 项。图 5 的八方法排名使用 997 个完整观测，两方法配对使用 1000 个观测。
- `Fig. 2e` 保留 45 个数据集和八种方法的四项排名得分。原表已将各项统一为高分对应较高排名。保留原始的 `NA` 和 `inf` 标记。原表将 `NA` 归为方法在预测时出错。Tangram 与 gimVI 的完整配对有 40 组，编号 3、5、8、34 和 45 未纳入两方法完整配对汇总。

## 校验范围

每次写入时，脚本都重新打开输出表，逐单元格核对数值、标记和缺失位置。三个空间得分需要 17 位有效数字才能按浮点值精确读回，脚本在写入时保留了这些数值的精度。输出另建工作簿，不复制原件的批注、外部链接、公式、图片或作者元数据。归档时间统一为固定占位日期，便于比较不同运行的输出。

本次核验中，在线与离线两种运行模式得到的精简文件逐字节相同。将原始文件和精简文件分别交给绘图脚本的 `read_scores`，单细胞的两个数组、空间数据的八个方法名、逐基因评分数组及跨数据集排名差值全部一致。另行核对了表 10 的分项，以及空间数据中全部 360 组方法与数据集组合的原始排名记录。

| 原始工作簿 | SHA-256 |
|---|---|
| scores.xlsx | `7adee1211206c4071981a402617c293048baeeeaf415b68ecd13383678003b5e` |
| sp2.xlsx | `9a3453177ea6860878d9c3c750aefe660224629a46e0c726044975f4bfb47461` |
