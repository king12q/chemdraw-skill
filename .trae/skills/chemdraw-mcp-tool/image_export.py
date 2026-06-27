# -*- coding: utf-8 -*-
"""
图像导出模块

使用RDKit将分子/反应渲染为PNG/SVG格式的独立文件。
包含分子结构图、反应式、分子比较图的渲染。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from rdkit import Chem
from rdkit.Chem.Draw import rdMolDraw2D
from rdkit.Geometry import Point2D, Point3D

BOND_LINE_WIDTH = 2.0

MOL_PNG_SIZE = (1000, 800)
MOL_SVG_SIZE = (500, 400)

RXN_PNG_SIZE = (1600, 480)
RXN_SVG_SIZE = (900, 270)

LABEL_PAD = 0.9
PLUS_GAP = 1.2
ARROW_LENGTH = 4.0
ARROW_PAD = 0.9
CONDITIONS_FONT = 0.55

CMP_PANEL = (500, 450)


def _draw_molecule(drawer, mol, legend: str, annotate_stereo: bool = False) -> None:
    """在drawer上绘制分子"""
    drawer.drawOptions().bondLineWidth = BOND_LINE_WIDTH
    if annotate_stereo:
        drawer.drawOptions().addStereoAnnotation = True
    rdMolDraw2D.PrepareAndDrawMolecule(drawer, mol, legend=legend)
    drawer.FinishDrawing()


def render_molecule_png(
    mol,
    legend: str = "",
    size: tuple[int, int] = MOL_PNG_SIZE,
    annotate_stereo: bool = False,
) -> bytes:
    """
    将分子渲染为PNG格式字节

    Args:
        mol: RDKit分子对象
        legend: 图例（显示在结构下方）
        size: 图像尺寸 (宽, 高)
        annotate_stereo: 是否标注立体化学(R/S, E/Z)

    Returns:
        PNG图像字节
    """
    drawer = rdMolDraw2D.MolDraw2DCairo(*size)
    _draw_molecule(drawer, mol, legend, annotate_stereo)
    return drawer.GetDrawingText()


def render_molecule_svg(
    mol,
    legend: str = "",
    size: tuple[int, int] = MOL_SVG_SIZE,
    annotate_stereo: bool = False,
) -> str:
    """
    将分子渲染为SVG格式字符串

    Args:
        mol: RDKit分子对象
        legend: 图例（显示在结构下方）
        size: 图像尺寸 (宽, 高)
        annotate_stereo: 是否标注立体化学

    Returns:
        SVG图像字符串
    """
    drawer = rdMolDraw2D.MolDraw2DSVG(*size)
    _draw_molecule(drawer, mol, legend, annotate_stereo)
    return drawer.GetDrawingText()


@dataclass(frozen=True)
class ReactionLayout:
    """反应布局：组合的分子、加号位置、箭头位置"""
    mol: Chem.Mol
    plus_positions: list[tuple[float, float]]
    arrow: tuple[tuple[float, float], tuple[float, float]]


def _shifted_copy(mol: Chem.Mol, dx: float, dy: float) -> Chem.Mol:
    """创建分子的平移副本"""
    copy = Chem.Mol(mol)
    conf = copy.GetConformer()
    for i in range(copy.GetNumAtoms()):
        p = conf.GetAtomPosition(i)
        conf.SetAtomPosition(i, Point3D(p.x + dx, p.y + dy, 0.0))
    return copy


def _compose_reaction(
    reactants: list[Chem.Mol], products: list[Chem.Mol]
) -> ReactionLayout:
    """
    组合反应布局：反应物 + 产物在一条中心线上

    Returns:
        ReactionLayout 对象
    """
    placed: list[Chem.Mol] = []
    plus_positions: list[tuple[float, float]] = []
    cursor = 0.0

    def place(mol: Chem.Mol) -> None:
        nonlocal cursor
        conf = mol.GetConformer()
        xs = [conf.GetAtomPosition(i).x for i in range(mol.GetNumAtoms())]
        ys = [conf.GetAtomPosition(i).y for i in range(mol.GetNumAtoms())]
        dx = cursor + LABEL_PAD - min(xs)
        dy = -(min(ys) + max(ys)) / 2
        placed.append(_shifted_copy(mol, dx, dy))
        cursor += LABEL_PAD + (max(xs) - min(xs)) + LABEL_PAD

    for i, mol in enumerate(reactants):
        if i > 0:
            plus_positions.append((cursor + PLUS_GAP / 2, 0.0))
            cursor += PLUS_GAP
        place(mol)

    arrow_tail = cursor + ARROW_PAD
    arrow_head = arrow_tail + ARROW_LENGTH
    cursor = arrow_head + ARROW_PAD

    for i, mol in enumerate(products):
        if i > 0:
            plus_positions.append((cursor + PLUS_GAP / 2, 0.0))
            cursor += PLUS_GAP
        place(mol)

    combined = placed[0]
    for m in placed[1:]:
        combined = Chem.CombineMols(combined, m)

    return ReactionLayout(
        combined, plus_positions, ((arrow_tail, 0.0), (arrow_head, 0.0))
    )


def _draw_reaction(drawer, reactants, products) -> tuple[tuple[float, float], float]:
    """
    绘制反应式（不包含反应条件）

    Returns:
        (箭头中点像素坐标, 缩放比例)
    """
    layout = _compose_reaction(reactants, products)
    drawer.drawOptions().bondLineWidth = BOND_LINE_WIDTH
    rdMolDraw2D.PrepareAndDrawMolecule(drawer, layout.mol)
    drawer.SetColour((0.0, 0.0, 0.0))

    for px, py in layout.plus_positions:
        drawer.DrawString("+", Point2D(px, py))

    (tx, ty), (hx, hy) = layout.arrow
    drawer.DrawArrow(Point2D(tx, ty), Point2D(hx, hy), True, 0.12)

    mid = drawer.GetDrawCoords(Point2D((tx + hx) / 2, 0.0))
    origin = drawer.GetDrawCoords(Point2D(0.0, 0.0))
    unit = drawer.GetDrawCoords(Point2D(1.0, 0.0))
    scale = abs(unit.x - origin.x)

    return (mid.x, mid.y), scale


def render_reaction_png(
    reactants: list[Chem.Mol],
    products: list[Chem.Mol],
    conditions: str = "",
    size: tuple[int, int] = RXN_PNG_SIZE,
) -> bytes:
    """
    将反应渲染为PNG格式字节

    Args:
        reactants: 反应物分子列表
        products: 产物分子列表
        conditions: 反应条件文本（显示在箭头上方）
        size: 图像尺寸

    Returns:
        PNG图像字节
    """
    drawer = rdMolDraw2D.MolDraw2DCairo(*size)
    (mid_x, mid_y), scale = _draw_reaction(drawer, reactants, products)
    drawer.FinishDrawing()
    png = drawer.GetDrawingText()

    if not conditions:
        return png

    import io
    from matplotlib import font_manager
    from PIL import Image, ImageDraw, ImageFont

    image = Image.open(io.BytesIO(png)).convert("RGB")
    draw = ImageDraw.Draw(image)

    font = ImageFont.truetype(
        font_manager.findfont("DejaVu Sans"),
        size=max(10, round(CONDITIONS_FONT * scale)),
    )

    draw.text(
        (mid_x, mid_y - 0.35 * scale),
        conditions,
        fill=(0, 0, 0),
        font=font,
        anchor="ms",
    )

    out = io.BytesIO()
    image.save(out, format="PNG")
    return out.getvalue()


def render_reaction_svg(
    reactants: list[Chem.Mol],
    products: list[Chem.Mol],
    conditions: str = "",
    size: tuple[int, int] = RXN_SVG_SIZE,
) -> str:
    """
    将反应渲染为SVG格式字符串

    Args:
        reactants: 反应物分子列表
        products: 产物分子列表
        conditions: 反应条件文本
        size: 图像尺寸

    Returns:
        SVG图像字符串
    """
    drawer = rdMolDraw2D.MolDraw2DSVG(*size)
    (mid_x, mid_y), scale = _draw_reaction(drawer, reactants, products)
    drawer.FinishDrawing()
    svg = drawer.GetDrawingText()

    if not conditions:
        return svg

    from xml.sax.saxutils import escape

    text_el = (
        f"<text x='{mid_x:.1f}' y='{mid_y - 0.35 * scale:.1f}' "
        f"text-anchor='middle' font-family='sans-serif' "
        f"font-size='{CONDITIONS_FONT * scale:.1f}px' fill='#000000'>"
        f"{escape(conditions)}</text>\n"
    )

    return svg.replace("</svg>", text_el + "</svg>")


def write_files(base: Path, artifacts: dict[str, bytes | str]) -> dict[str, str]:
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


def _mcs_diff_highlights(
    mols: list[Chem.Mol],
) -> tuple[list[list[int]], list[list[int]]]:
    """
    计算各分子中不属于最大公共子结构(MCS)的原子和键

    Returns:
        (原子高亮列表, 键高亮列表) - 每个分子对应一个列表
    """
    from rdkit.Chem import rdFMCS

    mcs = rdFMCS.FindMCS(mols, timeout=10)
    query = Chem.MolFromSmarts(mcs.smartsString) if mcs.smartsString else None
    atom_highlights: list[list[int]] = []
    bond_highlights: list[list[int]] = []

    for mol in mols:
        match = set(mol.GetSubstructMatch(query)) if query is not None else set()
        atom_highlights.append(
            [a.GetIdx() for a in mol.GetAtoms() if a.GetIdx() not in match]
        )
        bond_highlights.append(
            [
                b.GetIdx()
                for b in mol.GetBonds()
                if b.GetBeginAtomIdx() not in match or b.GetEndAtomIdx() not in match
            ]
        )

    return atom_highlights, bond_highlights


def _draw_comparison(drawer, mols, labels) -> None:
    """绘制分子比较图，高亮差异部分"""
    atom_hl, bond_hl = _mcs_diff_highlights(mols)
    drawer.drawOptions().bondLineWidth = BOND_LINE_WIDTH
    prepared = [rdMolDraw2D.PrepareMolForDrawing(m) for m in mols]
    drawer.DrawMolecules(
        prepared,
        highlightAtoms=atom_hl,
        highlightBonds=bond_hl,
        legends=list(labels or [""] * len(mols)),
    )
    drawer.FinishDrawing()


def render_comparison_png(
    mols: list[Chem.Mol],
    labels: list[str] | None = None,
    panel: tuple[int, int] = CMP_PANEL,
) -> bytes:
    """
    渲染分子比较图（PNG），高亮差异部分

    Args:
        mols: 分子列表（2-4个）
        labels: 每个分子的标签
        panel: 单格面板尺寸

    Returns:
        PNG图像字节
    """
    drawer = rdMolDraw2D.MolDraw2DCairo(panel[0] * len(mols), panel[1], *panel)
    _draw_comparison(drawer, mols, labels)
    return drawer.GetDrawingText()


def render_comparison_svg(
    mols: list[Chem.Mol],
    labels: list[str] | None = None,
    panel: tuple[int, int] = CMP_PANEL,
) -> str:
    """
    渲染分子比较图（SVG），高亮差异部分

    Args:
        mols: 分子列表（2-4个）
        labels: 每个分子的标签
        panel: 单格面板尺寸

    Returns:
        SVG图像字符串
    """
    drawer = rdMolDraw2D.MolDraw2DSVG(panel[0] * len(mols), panel[1], *panel)
    _draw_comparison(drawer, mols, labels)
    return drawer.GetDrawingText()
