# -*- coding: utf-8 -*-
"""
光谱绘制模块
"""

import io
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import matplotlib
matplotlib.use("Agg")
from matplotlib import rc_context
from matplotlib.figure import Figure

SPECTRUM_TYPES = {
    "ir": {"title": "IR spectrum", "x_label": "Wavenumber [cm⁻¹]", "y_label": "Transmission [%]", "x_range": (400, 4000), "invert_x": True, "kind": "transmission", "shape": "lorentz", "width": 30},
    "nir": {"title": "NIR spectrum", "x_label": "Wavenumber [cm⁻¹]", "y_label": "Absorbance", "x_range": (4000, 10000), "invert_x": True, "kind": "absorption", "shape": "gauss", "width": 150},
    "raman": {"title": "Raman spectrum", "x_label": "Raman shift [cm⁻¹]", "y_label": "Intensity", "x_range": (200, 3600), "invert_x": False, "kind": "absorption", "shape": "lorentz", "width": 20},
    "uv_vis": {"title": "UV/Vis spectrum", "x_label": "Wavelength λ [nm]", "y_label": "Absorbance", "x_range": (200, 800), "invert_x": False, "kind": "absorption", "shape": "gauss", "width": 20},
    "fluorescence": {"title": "Fluorescence spectrum", "x_label": "Wavelength λ [nm]", "y_label": "Relative intensity", "x_range": (300, 800), "invert_x": False, "kind": "absorption", "shape": "gauss", "width": 25},
    "ord": {"title": "ORD spectrum", "x_label": "Wavelength λ [nm]", "y_label": "Specific rotation [α]", "x_range": (200, 600), "invert_x": False, "kind": "cotton", "shape": "gauss", "width": 25},
    "cd": {"title": "CD spectrum", "x_label": "Wavelength λ [nm]", "y_label": "Δε", "x_range": (200, 600), "invert_x": False, "kind": "signed", "shape": "gauss", "width": 20},
    "nmr_1h": {"title": "¹H NMR spectrum", "x_label": "δ [ppm]", "y_label": "Intensity", "x_range": (0, 12), "invert_x": True, "kind": "absorption", "shape": "lorentz", "width": 0.03},
    "nmr_13c": {"title": "¹³C NMR spectrum", "x_label": "δ [ppm]", "y_label": "Intensity", "x_range": (0, 220), "invert_x": True, "kind": "absorption", "shape": "lorentz", "width": 0.5},
    "ms": {"title": "Mass spectrum", "x_label": "m/z", "y_label": "Relative intensity [%]", "x_range": (0, 0), "invert_x": False, "kind": "bars", "shape": "", "width": 0},
}


def _peak_value(kind: str, shape: str, position: float, intensity: float, width: float, x: float) -> float:
    """计算峰在x处的值"""
    u = (x - position) / width if width > 0 else 0

    if kind == "cotton":
        return intensity * u * math.exp(0.5 - u * u / 2)
    if shape == "gauss":
        return intensity * math.exp(-(u * u) / 2)
    if shape == "lorentz":
        return intensity / (1 + u * u) if width > 0 else intensity
    return intensity


def _parse_peaks(peaks: Sequence, cfg: dict) -> list:
    """解析峰列表"""
    parsed = [
        {
            "position": float(p.get("position", 0)),
            "intensity": float(p.get("intensity", 1.0)),
            "width": float(p.get("width") or cfg["width"]),
            "label": str(p.get("label", "")),
        }
        for p in peaks
    ]

    norm = max(abs(p["intensity"]) for p in parsed) or 1
    signed = cfg["kind"] in ("signed", "cotton")

    for p in parsed:
        p["intensity"] = (p["intensity"] if signed else abs(p["intensity"])) / norm

    return parsed


def _build_figure(spectrum_type: str, peaks: Sequence, title: str) -> Figure:
    """构建matplotlib图形"""
    cfg = SPECTRUM_TYPES.get(spectrum_type)
    if not cfg:
        raise ValueError(f"Unknown spectrum type: {spectrum_type}")

    parsed = _parse_peaks(peaks, cfg)
    fig = Figure(figsize=(10, 6.5), dpi=100)
    ax = fig.add_subplot()

    if cfg["kind"] == "bars":
        x_vals = [p["position"] for p in parsed]
        y_vals = [100.0 * p["intensity"] for p in parsed]
        ax.vlines(x_vals, 0, y_vals, color="#1a1a1a", linewidth=1.5)
        ax.set_ylim(0, 112)
        ax.set_xlim(0, max(x_vals) * 1.1 if x_vals else 100)
    else:
        x_range = cfg["x_range"]
        xs = []
        ys = []
        for p in parsed:
            lo = p["position"] - 3 * p["width"]
            hi = p["position"] + 3 * p["width"]
            for x in [lo + i * (hi - lo) / 100 for i in range(101)]:
                xs.append(x)
                ys.append(_peak_value(cfg["kind"], cfg["shape"], p["position"], p["intensity"], p["width"], x))

        if cfg["kind"] == "transmission":
            ys = [max(0.0, 100.0 - 95.0 * y) for y in ys]
            ax.set_ylim(-2, 112)
        elif cfg["kind"] in ("signed", "cotton"):
            ax.axhline(0, color="#888888", linewidth=0.8)
            limit = 1.25 * max(abs(y) for y in ys) if ys else 1
            ax.set_ylim(-limit, limit)
        else:
            ax.set_ylim(0, 1.18)

        ax.plot(xs, ys, color="#1a1a1a", linewidth=1.2)

    lo = min(cfg["x_range"][0], min(p["position"] - 3 * p["width"] for p in parsed))
    hi = max(cfg["x_range"][1], max(p["position"] + 3 * p["width"] for p in parsed))
    ax.set_xlim(lo, hi)

    if cfg["invert_x"]:
        ax.invert_xaxis()

    ax.set_xlabel(cfg["x_label"])
    ax.set_ylabel(cfg["y_label"])
    ax.set_title(f"{cfg['title']}: {title}" if title else cfg["title"])
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()

    return fig


def render_spectrum_png(
    spectrum_type: str, peaks: Sequence, title: str = "", dpi: int = 150
) -> bytes:
    """渲染光谱为PNG"""
    fig = _build_figure(spectrum_type, peaks, title)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, facecolor="white")
    return buf.getvalue()


def render_spectrum_svg(
    spectrum_type: str, peaks: Sequence, title: str = ""
) -> str:
    """渲染光谱为SVG"""
    fig = _build_figure(spectrum_type, peaks, title)
    buf = io.BytesIO()
    with rc_context({"svg.fonttype": "none"}):
        fig.savefig(buf, format="svg", facecolor="white")
    return buf.getvalue().decode("utf-8")
