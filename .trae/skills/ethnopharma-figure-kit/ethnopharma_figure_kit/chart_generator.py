# -*- coding: utf-8 -*-
"""
数据统计图生成模块

使用 matplotlib 生成文献计量、分类统计等学术图表。
"""

import io
from pathlib import Path
from typing import List, Dict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm


def _setup_chinese_font():
    """设置中文字体"""
    try:
        plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "Arial Unicode MS", "DejaVu Sans"]
        plt.rcParams["axes.unicode_minus"] = False
    except Exception:
        pass


_setup_chinese_font()


def generate_publication_trend(
    years: List[int] = None,
    counts: List[int] = None,
    title: str = "年度发表文献数量趋势",
    xlabel: str = "年份",
    ylabel: str = "文献数量",
    output_path: str = None,
) -> dict:
    """
    生成文献发表趋势折线图

    Args:
        years: 年份列表
        counts: 对应年份的文献数量
        title: 图表标题
        xlabel: x轴标签
        ylabel: y轴标签
        output_path: 输出文件路径

    Returns:
        包含路径和数据的字典
    """
    if years is None or counts is None:
        years = list(range(2014, 2025))
        counts = [12, 18, 25, 32, 45, 58, 72, 88, 95, 112, 130]

    fig, ax = plt.subplots(figsize=(10, 6))

    ax.plot(years, counts, marker="o", linewidth=2, color="#2c5aa0", markersize=6)
    ax.fill_between(years, counts, alpha=0.15, color="#2c5aa0")

    ax.set_title(title, fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel(xlabel, fontsize=11)
    ax.set_ylabel(ylabel, fontsize=11)

    ax.grid(True, alpha=0.3, linestyle="--")
    ax.spines[["top", "right"]].set_visible(False)

    for x, y in zip(years, counts):
        ax.annotate(str(y), (x, y), textcoords="offset points",
                    xytext=(0, 10), ha="center", fontsize=9)

    fig.tight_layout()

    png_data = io.BytesIO()
    fig.savefig(png_data, format="png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    png_bytes = png_data.getvalue()

    result = {
        "success": True,
        "figure_type": "publication_trend",
        "title": title,
        "years": years,
        "counts": counts,
        "png_data": png_bytes,
    }

    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        Path(output_path).write_bytes(png_bytes)
        result["file_path"] = output_path

    return result


def generate_compound_class_pie(
    data: Dict[str, int] = None,
    title: str = "化合物结构类型分布",
    output_path: str = None,
) -> dict:
    """
    生成化合物类型分布饼图

    Args:
        data: 类别-数量字典
        title: 图表标题
        output_path: 输出文件路径

    Returns:
        包含路径和数据的字典
    """
    if data is None:
        data = {
            "黄酮类": 35,
            "生物碱类": 25,
            "萜类": 18,
            "多酚类": 12,
            "皂苷类": 6,
            "其他": 4,
        }

    labels = list(data.keys())
    sizes = list(data.values())

    colors = ["#2c5aa0", "#5b9bd5", "#70ad47", "#ffc000", "#ed7d31", "#a5a5a5"]

    fig, ax = plt.subplots(figsize=(9, 7))

    wedges, texts, autotexts = ax.pie(
        sizes,
        labels=labels,
        autopct="%1.1f%%",
        colors=colors[:len(labels)],
        startangle=90,
        pctdistance=0.85,
        wedgeprops=dict(width=0.4, edgecolor="w", linewidth=2),
    )

    for t in texts:
        t.set_fontsize(10)
    for t in autotexts:
        t.set_fontsize(9)
        t.set_color("white")
        t.set_fontweight("bold")

    ax.set_title(title, fontsize=14, fontweight="bold", pad=20)

    fig.tight_layout()

    png_data = io.BytesIO()
    fig.savefig(png_data, format="png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    png_bytes = png_data.getvalue()

    result = {
        "success": True,
        "figure_type": "compound_class_pie",
        "title": title,
        "data": data,
        "png_data": png_bytes,
    }

    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        Path(output_path).write_bytes(png_bytes)
        result["file_path"] = output_path

    return result


def generate_activity_distribution(
    data: Dict[str, int] = None,
    title: str = "药理活性类型分布",
    output_path: str = None,
) -> dict:
    """
    生成药理活性分布柱状图

    Args:
        data: 活性类型-数量字典
        title: 图表标题
        output_path: 输出文件路径

    Returns:
        包含路径和数据的字典
    """
    if data is None:
        data = {
            "抗氧化": 45,
            "抗炎": 38,
            "抗肿瘤": 32,
            "抗菌": 28,
            "神经保护": 22,
            "心血管保护": 18,
            "免疫调节": 15,
            "降血糖": 12,
        }

    labels = list(data.keys())
    values = list(data.values())

    sorted_pairs = sorted(zip(values, labels), reverse=True)
    values = [p[0] for p in sorted_pairs]
    labels = [p[1] for p in sorted_pairs]

    fig, ax = plt.subplots(figsize=(10, 6))

    bars = ax.bar(range(len(labels)), values, color="#2c5aa0", alpha=0.85, width=0.7)

    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=30, ha="right", fontsize=10)
    ax.set_ylabel("化合物数量", fontsize=11)
    ax.set_title(title, fontsize=14, fontweight="bold", pad=15)

    ax.grid(True, alpha=0.3, linestyle="--", axis="y")
    ax.spines[["top", "right"]].set_visible(False)

    for bar, val in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.5,
            str(val),
            ha="center",
            va="bottom",
            fontsize=9,
        )

    fig.tight_layout()

    png_data = io.BytesIO()
    fig.savefig(png_data, format="png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    png_bytes = png_data.getvalue()

    result = {
        "success": True,
        "figure_type": "activity_distribution",
        "title": title,
        "data": dict(zip(labels, values)),
        "png_data": png_bytes,
    }

    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        Path(output_path).write_bytes(png_bytes)
        result["file_path"] = output_path

    return result
