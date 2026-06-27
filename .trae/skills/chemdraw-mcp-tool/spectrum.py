# -*- coding: utf-8 -*-
"""
光谱绘制模块

使用matplotlib从峰列表绘制各种类型的示意图谱：
IR, NIR, Raman, UV/Vis, 荧光, ORD, CD, ¹H NMR, ¹³C NMR, MS
"""

from __future__ import annotations

import io
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import matplotlib
matplotlib.use("Agg")
from matplotlib import rc_context
from matplotlib.figure import Figure


@dataclass(frozen=True)
class SpectrumConfig:
    """光谱类型配置"""
    title: str
    x_label: str
    y_label: str
    x_default: tuple[float, float]
    invert_x: bool
    kind: str  # absorption | transmission | signed | cotton | bars
    shape: str  # lorentz | gauss | ""
    default_width: float


SPECTRUM_TYPES: dict[str, SpectrumConfig] = {
    "ir": SpectrumConfig(
        "IR spectrum", "Wavenumber [cm⁻¹]", "Transmission [%]",
        (400, 4000), True, "transmission", "lorentz", 30,
    ),
    "nir": SpectrumConfig(
        "NIR spectrum", "Wavenumber [cm⁻¹]", "Absorbance",
        (4000, 10000), True, "absorption", "gauss", 150,
    ),
    "raman": SpectrumConfig(
        "Raman spectrum", "Raman shift [cm⁻¹]", "Intensity",
        (200, 3600), False, "absorption", "lorentz", 20,
    ),
    "uv_vis": SpectrumConfig(
        "UV/Vis spectrum", "Wavelength λ [nm]", "Absorbance",
        (200, 800), False, "absorption", "gauss", 20,
    ),
    "fluorescence": SpectrumConfig(
        "Fluorescence spectrum", "Wavelength λ [nm]", "Relative intensity",
        (300, 800), False, "absorption", "gauss", 25,
    ),
    "ord": SpectrumConfig(
        "ORD spectrum", "Wavelength λ [nm]", "Specific rotation [α]",
        (200, 600), False, "cotton", "gauss", 25,
    ),
    "cd": SpectrumConfig(
        "CD spectrum", "Wavelength λ [nm]", "Δε",
        (200, 600), False, "signed", "gauss", 20,
    ),
    "nmr_1h": SpectrumConfig(
        "¹H NMR spectrum", "δ [ppm]", "Intensity",
        (0, 12), True, "absorption", "lorentz", 0.03,
    ),
    "nmr_13c": SpectrumConfig(
        "¹³C NMR spectrum", "δ [ppm]", "Intensity",
        (0, 220), True, "absorption", "lorentz", 0.5,
    ),
    "ms": SpectrumConfig(
        "Mass spectrum", "m/z", "Relative intensity [%]",
        (0, 0), False, "bars", "", 0,
    ),
}


LABEL_BASE_ABOVE = 8
LABEL_BASE_BELOW = -14
LABEL_STACK_STEP = 12
LABEL_NEAR_FRAC = 0.06

_TRANSMISSION_DEPTH = 95.0
_CURVE_POINTS = 2000


@dataclass(frozen=True)
class _Peak:
    position: float
    intensity: float
    width: float
    label: str


def _get_config(spectrum_type: str) -> SpectrumConfig:
    """获取光谱类型配置"""
    cfg = SPECTRUM_TYPES.get(spectrum_type)
    if cfg is None:
        raise ValueError(
            f"未知光谱类型 {spectrum_type!r} — "
            f"可选类型: {sorted(SPECTRUM_TYPES)}"
        )
    return cfg


def _parse_peaks(cfg: SpectrumConfig, peaks: Sequence[Mapping]) -> list[_Peak]:
    """解析并归一化峰列表"""
    if not peaks:
        raise ValueError("至少需要一个峰")

    parsed = [
        _Peak(
            position=float(p["position"]),
            intensity=float(p.get("intensity", 1.0)),
            width=float(p.get("width") or cfg.default_width),
            label=str(p.get("label", "") or ""),
        )
        for p in peaks
    ]

    norm = max(abs(p.intensity) for p in parsed)
    if norm == 0:
        raise ValueError("所有强度都是0 — 至少有一个必须非零")

    signed = cfg.kind in ("signed", "cotton")
    return [
        _Peak(
            p.position,
            (p.intensity if signed else abs(p.intensity)) / norm,
            p.width,
            p.label,
        )
        for p in parsed
    ]


def _x_range(cfg: SpectrumConfig, peaks: list[_Peak]) -> tuple[float, float]:
    """计算x轴范围"""
    lo = min(p.position - 3 * p.width for p in peaks)
    hi = max(p.position + 3 * p.width for p in peaks)

    if cfg.kind == "bars":
        return 0.0, hi * 1.1
    return min(cfg.x_default[0], lo), max(cfg.x_default[1], hi)


def _sample_points(cfg: SpectrumConfig, peaks: list[_Peak]) -> list[float]:
    """生成采样点（均匀网格 + 每个峰的关键点）"""
    lo, hi = _x_range(cfg, peaks)
    step = (hi - lo) / _CURVE_POINTS
    xs = {lo + i * step for i in range(_CURVE_POINTS + 1)}

    for p in peaks:
        for k in (-3, -2, -1, -0.5, 0, 0.5, 1, 2, 3):
            xs.add(p.position + k * p.width)

    return sorted(x for x in xs if lo <= x <= hi)


def _peak_value(cfg: SpectrumConfig, p: _Peak, x: float) -> float:
    """计算单个峰在给定x处的强度值"""
    u = (x - p.position) / p.width

    if cfg.kind == "cotton":
        return p.intensity * u * math.exp(0.5 - u * u / 2)
    if cfg.shape == "gauss":
        return p.intensity * math.exp(-(u * u) / 2)

    return p.intensity / (1 + u * u)


def build_curve(
    spectrum_type: str, peaks: Sequence[Mapping]
) -> tuple[list[float], list[float]]:
    """
    计算光谱曲线

    Args:
        spectrum_type: 光谱类型
        peaks: 峰列表，每个峰包含 position, intensity, width, label

    Returns:
        (x值列表, y值列表)
    """
    cfg = _get_config(spectrum_type)
    parsed = _parse_peaks(cfg, peaks)

    if cfg.kind == "bars":
        return (
            [p.position for p in parsed],
            [100.0 * p.intensity for p in parsed],
        )

    xs = _sample_points(cfg, parsed)
    ys = [sum(_peak_value(cfg, p, x) for p in parsed) for x in xs]

    if cfg.kind == "transmission":
        ys = [max(0.0, 100.0 - _TRANSMISSION_DEPTH * y) for y in ys]

    return xs, ys


def _apex(cfg: SpectrumConfig, p: _Peak) -> tuple[float, float, bool]:
    """获取峰的顶点坐标和标签方向（上方/下方）"""
    if cfg.kind == "transmission":
        return p.position, 100.0 - _TRANSMISSION_DEPTH * p.intensity, False
    if cfg.kind == "bars":
        return p.position, 100.0 * p.intensity, True
    if cfg.kind == "cotton":
        return p.position + p.width, p.intensity, p.intensity > 0
    return p.position, p.intensity, p.intensity > 0


def _build_figure(
    spectrum_type: str,
    peaks: Sequence[Mapping],
    title: str,
    figsize: tuple[float, float],
) -> Figure:
    """构建matplotlib图形"""
    cfg = _get_config(spectrum_type)
    parsed = _parse_peaks(cfg, peaks)
    x, y = build_curve(spectrum_type, peaks)

    fig = Figure(figsize=figsize, dpi=100)
    ax = fig.add_subplot()

    if cfg.kind == "bars":
        ax.vlines(x, 0, y, color="#1a1a1a", linewidth=1.5)
        ax.set_ylim(0, 112)
    else:
        ax.plot(x, y, color="#1a1a1a", linewidth=1.2)

    if cfg.kind == "transmission":
        ax.set_ylim(-2, 112)
    elif cfg.kind in ("signed", "cotton"):
        ax.axhline(0, color="#888888", linewidth=0.8)
        limit = 1.25 * max(abs(v) for v in y)
        ax.set_ylim(-limit, limit)
    elif cfg.kind == "absorption":
        ax.set_ylim(0, 1.18)

    x_lo, x_hi = _x_range(cfg, parsed)
    ax.set_xlim(x_lo, x_hi)

    if cfg.invert_x:
        ax.invert_xaxis()

    ax.set_xlabel(cfg.x_label)
    ax.set_ylabel(cfg.y_label)
    ax.set_title(f"{cfg.title}: {title}" if title else cfg.title)
    ax.spines[["top", "right"]].set_visible(False)

    fig.tight_layout()

    span = abs(x_hi - x_lo)
    y_lo = ax.get_ylim()[0]
    y_span = ax.get_ylim()[1] - y_lo
    px_per_pt = fig.dpi / 72.0

    labeled = sorted(
        ((_apex(cfg, p), p) for p in parsed if p.label),
        key=lambda item: item[0][0],
    )

    prev_x: float | None = None
    prev_above: bool | None = None
    stack = 0

    for (lx, ly, above), p in labeled:
        near = prev_x is not None and abs(lx - prev_x) < LABEL_NEAR_FRAC * span
        stack = (stack + 1) % 3 if (near and above == prev_above) else 0

        offset = (
            LABEL_BASE_ABOVE + stack * LABEL_STACK_STEP
            if above
            else LABEL_BASE_BELOW - stack * LABEL_STACK_STEP
        )

        if not above:
            anchor_px = ax.transData.transform((lx, ly))[1]
            floor_px = ax.transData.transform((lx, y_lo + 0.04 * y_span))[1]
            min_offset = (floor_px - anchor_px) / px_per_pt
            offset = max(offset, min_offset)

        ax.annotate(
            p.label,
            xy=(lx, ly),
            xytext=(0, offset),
            textcoords="offset points",
            ha="center",
            fontsize=9,
        )

        prev_x, prev_above = lx, above

    return fig


def render_spectrum_png(
    spectrum_type: str,
    peaks: Sequence[Mapping],
    title: str = "",
    figsize: tuple[float, float] = (10.0, 6.5),
    dpi: int = 150,
) -> bytes:
    """
    渲染光谱为PNG字节

    Args:
        spectrum_type: 光谱类型
        peaks: 峰列表
        title: 标题
        figsize: 图形尺寸（英寸）
        dpi: 分辨率

    Returns:
        PNG图像字节
    """
    fig = _build_figure(spectrum_type, peaks, title, figsize)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, facecolor="white")
    return buf.getvalue()


def render_spectrum_svg(
    spectrum_type: str,
    peaks: Sequence[Mapping],
    title: str = "",
    figsize: tuple[float, float] = (10.0, 6.5),
) -> str:
    """
    渲染光谱为SVG字符串

    Args:
        spectrum_type: 光谱类型
        peaks: 峰列表
        title: 标题
        figsize: 图形尺寸（英寸）

    Returns:
        SVG图像字符串
    """
    fig = _build_figure(spectrum_type, peaks, title, figsize)
    buf = io.BytesIO()
    with rc_context({"svg.fonttype": "none"}):
        fig.savefig(buf, format="svg", facecolor="white")
    return buf.getvalue().decode("utf-8")


def write_files(base: Path, artifacts: dict) -> dict:
    """
    将多种格式的图像写入文件

    Args:
        base: 基础路径（不含扩展名）
        artifacts: {格式: 内容} 字典

    Returns:
        {格式: 绝对路径字符串} 字典
    """
    base.parent.mkdir(parents=True, exist_ok=True)
    written: dict[str, str] = {}
    for fmt, content in artifacts.items():
        path = base.with_suffix(f".{fmt}")
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
        written[fmt] = str(path)
    return written
