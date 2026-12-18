"""生成 LOL 测试集的场景对照图和局部亮度误差表。

先运行 study.py。--root 指定包含 lol.zip 和 results 的目录，
--out 指定图片和 cases.csv 的输出目录。坐标从原图左上角的 (0, 0) 开始。
"""

import argparse
import csv
import os
from pathlib import Path
from zipfile import ZipFile

import cv2 as cv
import matplotlib as mpl
import numpy as np

mpl.use("Agg")
from matplotlib import font_manager as fm
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle


# 在实拍参考图上按可辨识物体固定位置，不根据方法的评分选择窗口。
# 22 和 23 在相同位置观察织物纹路。所有窗口宽 150、高 100 像素。
WINDOWS = {
    1: (235, 78),     # 玻璃柜后的书脊
    22: (128, 125),   # 织物褶皱和细线
    23: (128, 125),
    55: (308, 144),   # 包装图文
    79: (400, 216),   # 金属碗与叠盘
    111: (330, 186),  # 金属筒的孔洞
    146: (346, 41),   # 交叠衣架
    179: (182, 95),   # 彩线与流苏
    493: (12, 37),    # 彩色织物花纹
    547: (130, 194),  # 斜向文字
    665: (99, 159),   # 仪表数字与格栅
    669: (186, 64),   # 球瓶和上方图案
    748: (342, 232),  # 泳池出发台
    778: (245, 152),  # 看台座椅
    780: (250, 111),  # 门窗和反光
}
WIDTH, HEIGHT = 150, 100
PANELS = (
    ("input", "低照度输入"), ("gamma", "固定伽马"), ("zero", "Zero-DCE"),
    ("light", "仅调明度"), ("full", "完整方案"), ("ref", "实拍参考"),
    ("color", "收缩前局部"), ("full", "收缩后局部"), ("ref", "实拍参考局部"),
)


def fonts():
    """优先使用微软雅黑，兼容 Colab 上安装的思源黑体和 Noto 字体。"""
    names = {f.name for f in fm.fontManager.ttflist}
    preferred = ("Microsoft YaHei", "Noto Sans CJK SC", "Noto Sans SC",
                 "Source Han Sans SC", "SimHei", "PingFang SC", "Noto Sans CJK JP")
    cjk = next((name for name in preferred if name in names), None)
    if cjk is None:
        # 在已启动的笔记本内安装字体后，重新登记新发现的字体。
        for path in fm.findSystemFonts():
            if "noto" in path.lower() and "cjk" in path.lower():
                fm.fontManager.addfont(path)
        names = {f.name for f in fm.fontManager.ttflist}
        cjk = next((name for name in preferred if name in names), None)
    if not cjk:
        raise RuntimeError("请先安装简体中文字体，如 Noto Sans CJK SC。")
    latin = "Arial" if "Arial" in names else "Liberation Sans"
    if latin not in names:
        latin = "DejaVu Sans"
    return [latin, cjk]


def decode(data):
    bgr = cv.imdecode(data, cv.IMREAD_COLOR)
    if bgr is None or bgr.shape != (400, 600, 3):
        raise ValueError("请使用未经缩放的 600×400 像素原始图像与预测。")
    return cv.cvtColor(bgr, cv.COLOR_BGR2RGB)


def read_scene(root, archive, number):
    images = {}
    for method in ("input", "gamma", "zero", "light", "color", "full"):
        path = root / "results" / f"{number}_{method}.png"
        images[method] = decode(np.fromfile(path, dtype=np.uint8))
    name = f"lol_dataset/eval15/high/{number}.png"
    images["ref"] = decode(np.frombuffer(archive.read(name), dtype=np.uint8))
    return images


def luminance(rgb):
    a = rgb.astype(np.float32) / 255
    return .299 * a[..., 0] + .587 * a[..., 1] + .114 * a[..., 2]


def gradient(y):
    # 在整幅图计算梯度再取窗口，避免在窗口边缘引入额外的反射填充。
    dx = cv.Sobel(y * 255, cv.CV_32F, 1, 0, scale=.125)
    dy = cv.Sobel(y * 255, cv.CV_32F, 0, 1, scale=.125)
    return np.hypot(dx, dy)


def errors(images, roi):
    """按 0～255 灰度级计算均方根误差和梯度幅值的平均绝对误差。"""
    ref = luminance(images["ref"])
    g_ref = gradient(ref)
    rmse, grad = [], []
    for method in ("color", "full"):
        y = luminance(images[method])
        diff = (y[roi] - ref[roi]) * 255
        rmse.append(np.sqrt(np.mean(diff ** 2, dtype=np.float64)))
        grad.append(np.abs(gradient(y)[roi] - g_ref[roi]).mean(dtype=np.float64))
    return [*rmse, *grad]


def panel_figure(images, x, y, roi):
    # 在 17 cm 通栏内保持所有面板等宽等高，底排按原像素放大四倍。
    fig, grid = plt.subplots(3, 3, figsize=(17 / 2.54, 13.2 / 2.54), dpi=420)
    fig.subplots_adjust(left=.002, right=.998, bottom=.006, top=.953,
                        wspace=.038, hspace=.205)
    for i, (ax, (method, label)) in enumerate(zip(grid.flat, PANELS)):
        rgb = images[method]
        ax.imshow(rgb if i < 6 else rgb[roi],
                  interpolation="bilinear" if i < 6 else "nearest")
        ax.set_axis_off()
        ax.set_title(f"（{'一二三四五六七八九'[i]}）{label}",
                     pad=5, fontsize=8.8, fontweight="bold", color="black")
        if i < 6:
            # 深色细底衬保证浅区和暗区都能看清同一窗口的边界。
            for line, colour in ((1.05, "black"), (.60, "#FFE058")):
                ax.add_patch(Rectangle((x-.5, y-.5), WIDTH, HEIGHT, fill=False,
                                       linewidth=line, edgecolor=colour))
    fig.canvas.draw()
    return fig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, default=Path("cases"))
    parser.add_argument("--vector", action="store_true",
                        help="同时输出保留矢量文字和标区框的 PDF、SVG 文件")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    mpl.rcParams.update({"font.family": fonts(), "text.color": "black",
                         "figure.facecolor": "white", "savefig.facecolor": "white",
                         "axes.titlecolor": "black", "pdf.fonttype": 42,
                         "svg.fonttype": "none"})
    cv.setNumThreads(1)
    rows = []
    with ZipFile(args.root / "lol.zip") as z:
        for number, (x, y) in WINDOWS.items():
            images = read_scene(args.root, z, number)
            roi = np.s_[y:y+HEIGHT, x:x+WIDTH]
            rows.append([number, x, y, WIDTH, HEIGHT, *errors(images, roi)])
            fig = panel_figure(images, x, y, roi)
            if args.vector:
                fig.savefig(args.out / f"case_{number}.pdf", dpi=300)
                fig.savefig(args.out / f"case_{number}.svg", dpi=300)
            fig.savefig(args.out / f"case_{number}.png", dpi=420)
            plt.close(fig)

    with (args.out / "cases.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("id", "x", "y", "w", "h", "roi_color_rmse", "roi_full_rmse",
                         "roi_color_grad", "roi_full_grad"))
        writer.writerows(rows)


if __name__ == "__main__":
    main()
