# Low-light image enhancement

低照度图像增强中的亮度恢复与细节保真。用三组实拍照片观察光照映射、色度补偿与余弦域收缩的作用，也可以复算 LOL-v1 上的七组对照，检验使用参考亮度是否改变评分排序。

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mybagi/homework/blob/main/notebooks/LowLight_quickstart.ipynb)

![LOL 图 665、780 的输入、组合增强结果和正常曝光参考](assets/fig1.png)

上排的室内仪器和下排的深色场馆来自同一套测试数据。两幅图使用相同的参数。场馆地面在增强后偏亮，说明共同的亮度目标并不适合每个场景。

## 在 Colab 中运行

点击上方徽章，连接 CPU 运行时，依次运行前五个表单。默认使用 665 号图，另外两组为 179 和 780。示例图及已选参数随代码提供，默认流程不下载完整数据集、不要求 GPU 或挂载网盘。自选照片可在第 3 步填写文件路径，此时只生成结果，不计算参考指标。

复算完整实验时，依次启用最后三个可选步骤。若只需要数值，执行完前两个可选步骤即可。全量运行需要约 347 MB 的数据下载及额外输出空间。运行会更新同名结果文件。

## Repository structure

```text
homework/
├── README.md
├── requirements.txt
├── assets/
│   ├── example/           # 三对 LOL 示例
│   ├── fig1.png
│   ├── figures.csv        # 图号与运行后文件的对应关系
│   ├── tables.csv         # 表号与数据源的对应关系
│   ├── settings.csv       # 开发集确定的参数
│   └── summary.csv        # 原始实验汇总，供复算核对
├── notebooks/
│   └── LowLight_quickstart.ipynb
└── src/
    ├── prepare.py         # 数据及模型的校验与下载
    ├── demo.py            # 单图增强与比较
    ├── study.py           # 选参、Zero-DCE 推理、评测
    ├── diagnose.py        # 分区梯度、逐图差值与敏感性
    ├── plots.py           # 20 张方法与汇总图
    ├── cases.py           # 15 组场景对照和局部误差
    ├── check.py           # 汇总值和测试编号核对
    └── validate.py        # 屏蔽参考图与独立数值复核
```

## 本地运行

建议使用 Python 3.11。进入仓库根目录并在独立虚拟环境中安装依赖。Colab 默认沿用预装的数值库和 PyTorch。

```bash
git clone https://github.com/mybagi/homework.git
cd homework
python -m pip install -r requirements.txt
python -m src.demo --sample 665
```

在 `demo/665/` 中查看输出。默认参数下，665 号图像的组合方案 PSNR 约为 19.97 dB，SSIM 约为 0.7480。处理自有照片时可以运行 `python -m src.demo --image photo.jpg`。

### 复算与绘图

```bash
python -m src.prepare
python -m src.study
python -m src.diagnose
python -m src.check
python -m src.plots
python -m src.cases --root . --out cases
```

若自动下载不可用，可从下方来源手动下载原始文件到仓库根目录，分别命名为 `lol.zip` 和 `Epoch99.pth`，再次运行准备步骤。无需解压 LOL。程序会检查两个文件的 SHA-256。绘制中文图需要微软雅黑或 Noto Sans CJK 字体。

[图号索引](assets/figures.csv) 列出 35 幅图的生成模块和输出文件。[表格索引](assets/tables.csv) 标注 36 张表的来源。例如图 25 是仪器面板，对应 `cases/case_665.png`。表 26 的全图分数可在 `results/detail.csv` 中查找编号 665，局部误差则在 `cases/cases.csv` 中。

### 独立核验

运行完整评测后执行 `python -m src.validate`。程序将读取测试参考图的操作替换为常量图，复算并逐字节比较 105 份预测文件。随后从磁盘重新读图，独立核算直接和参考均值校正后的 PSNR、明度 SSIM 及直接输出的 CIEDE2000 色差，最后用 SciPy 双精度余弦变换复算四组错位网格。验证过程用临时目录保存复算图，不改写实验输出。

## 对照设计

485 对开发照片确定目标明度。按编号排序，从第 1 对起每隔 10 对取一对，在 49 对照片上依次选择阈值和色度增益指数。测试使用独立的 15 对照片。输出采用 8 位 RGB，先逐图计算指标，再对图像等权平均。Zero-DCE 使用作者公开权重，无额外训练。组合方案使用同域开发参考，两个方法利用的信息有所不同。

| 方案 | 直接 PSNR / dB | 明度 SSIM | 参考均值校正 PSNR / dB |
|---|---:|---:|---:|
| 原始输入 | 7.77 | 0.1935 | 18.78 |
| 局部均衡 | 9.63 | 0.4350 | 17.90 |
| 固定伽马 | 14.59 | 0.7101 | 22.25 |
| Zero-DCE | 14.86 | 0.6652 | 21.05 |
| 仅调明度 | 15.83 | 0.7417 | 19.61 |
| 色度补偿 | 16.38 | 0.7420 | 20.84 |
| 组合方案 | 16.40 | 0.7665 | 20.91 |

最后一列把预测乘以参考图与输出图的明度均值比，再裁剪和量化。它使用了预测时无法获得的信息，只用于分析误差。保存的 PNG 均为直接输出。

`results/detail.csv` 保存 105 行逐图记录，`summary.csv` 汇总七组结果，`paired.csv` 对比逐一移除一幅图后的均值变化。局部窗口按可辨识结构固定，坐标从左上角零点起算，见 `cases/cases.csv`。跨平台运行可能出现末位浮点差异。

## 数据、模型与许可

- LOL 图像来自 Wei、Wang、Yang、Liu 的 [Deep Retinex Decomposition for Low-Light Enhancement](https://daooshee.github.io/BMVC2018website/)，以及 Yang 等的 [SGM-Low-Light 项目](https://github.com/flyywh/SGM-Low-Light#dataset-license)。[Kaggle 数据副本](https://www.kaggle.com/datasets/soumikrakshit/lol-dataset)由 Soumik Rakshit 维护。示例照片与裁剪、增强对照图按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 署名使用。
- Zero-DCE 来自 Guo 等的 [CVPR 2020 论文](https://li-chongyi.github.io/Proj_Zero-DCE.html)与[作者代码](https://github.com/Li-Chongyi/Zero-DCE)。程序按作者网络定义进行 CPU 推理。[原始模型参数](https://github.com/Li-Chongyi/Zero-DCE/blob/master/Zero-DCE_code/snapshots/Epoch99.pth)由作者发布，相关材料按作者声明仅用于非商业学术研究，参见 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)。
- 参考均值校正的文献对照见 [Multinex 补充材料 C.4](https://openaccess.thecvf.com/content/CVPR2026/supplemental/Brateanu_Multinex_Lightweight_Low-light_CVPR_2026_supplemental.pdf) 和 [CodeMTNet 表 6](https://openaccess.thecvf.com/content/WACV2026/html/Deng_Codebook_Knowledge_with_Mamba-Transformer_For_Low-Light_Image_Enhancement_WACV_2026_paper.html)。
