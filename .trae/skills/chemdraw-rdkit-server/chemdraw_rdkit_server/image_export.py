# -*- coding: utf-8 -*-
"""
图像导出模块
"""

from rdkit import Chem
from rdkit.Chem.Draw import rdMolDraw2D
from rdkit.Geometry import Point2D, Point3D

BOND_LINE_WIDTH = 2.0
MOL_SIZE = (1000, 800)
RXN_SIZE = (1600, 480)

LABEL_PAD = 0.9
PLUS_GAP = 1.2
ARROW_LENGTH = 4.0
ARROW_PAD = 0.9
CMP_PANEL = (500, 450)


def _draw_molecule(drawer, mol, legend: str, annotate_stereo: bool = False) -> None:
    """绘制分子"""
    drawer.drawOptions().bondLineWidth = BOND_LINE_WIDTH
    if annotate_stereo:
        drawer.drawOptions().addStereoAnnotation = True
    rdMolDraw2D.PrepareAndDrawMolecule(drawer, mol, legend=legend)
    drawer.FinishDrawing()


def render_molecule_png(
    mol,
    legend: str = "",
    size: tuple = MOL_SIZE,
    annotate_stereo: bool = False,
) -> bytes:
    """渲染分子为PNG"""
    drawer = rdMolDraw2D.MolDraw2DCairo(*size)
    _draw_molecule(drawer, mol, legend, annotate_stereo)
    return drawer.GetDrawingText()


def render_molecule_svg(
    mol,
    legend: str = "",
    size: tuple = (500, 400),
    annotate_stereo: bool = False,
) -> str:
    """渲染分子为SVG"""
    drawer = rdMolDraw2D.MolDraw2DSVG(*size)
    _draw_molecule(drawer, mol, legend, annotate_stereo)
    return drawer.GetDrawingText()


def _shifted_copy(mol: Chem.Mol, dx: float, dy: float) -> Chem.Mol:
    """创建分子的平移副本"""
    copy = Chem.Mol(mol)
    conf = copy.GetConformer()
    for i in range(copy.GetNumAtoms()):
        p = conf.GetAtomPosition(i)
        conf.SetAtomPosition(i, Point3D(p.x + dx, p.y + dy, 0.0))
    return copy


def _compose_reaction(reactants, products):
    """组合反应物和产物"""
    placed = []
    plus_positions = []
    cursor = 0.0

    def place(mol):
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

    return combined, plus_positions, ((arrow_tail, 0.0), (arrow_head, 0.0))


def _draw_reaction(drawer, reactants, products, conditions: str = ""):
    """绘制反应式"""
    layout, plus_positions, arrow = _compose_reaction(reactants, products)
    drawer.drawOptions().bondLineWidth = BOND_LINE_WIDTH
    rdMolDraw2D.PrepareAndDrawMolecule(drawer, layout)
    drawer.SetColour((0.0, 0.0, 0.0))

    for px, py in plus_positions:
        drawer.DrawString("+", Point2D(px, py))

    (tx, ty), (hx, hy) = arrow
    drawer.DrawArrow(Point2D(tx, ty), Point2D(hx, hy), True, 0.12)
    drawer.FinishDrawing()


def render_reaction_png(
    reactants, products, conditions: str = "", size: tuple = RXN_SIZE
) -> bytes:
    """渲染反应式为PNG"""
    drawer = rdMolDraw2D.MolDraw2DCairo(*size)
    _draw_reaction(drawer, reactants, products, conditions)
    return drawer.GetDrawingText()


def render_reaction_svg(
    reactants, products, conditions: str = "", size: tuple = (900, 270)
) -> str:
    """渲染反应式为SVG"""
    drawer = rdMolDraw2D.MolDraw2DSVG(*size)
    _draw_reaction(drawer, reactants, products, conditions)
    return drawer.GetDrawingText()


def _mcs_diff_highlights(mols):
    """计算MCS差异高亮"""
    from rdkit.Chem import rdFMCS

    mcs = rdFMCS.FindMCS(mols, timeout=10)
    query = Chem.MolFromSmarts(mcs.smartsString) if mcs.smartsString else None

    atom_highlights = []
    bond_highlights = []

    for mol in mols:
        match = set(mol.GetSubstructMatch(query)) if query else set()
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


def render_comparison_png(
    mols, labels=None, panel: tuple = CMP_PANEL
) -> bytes:
    """渲染分子比较图为PNG"""
    atom_hl, bond_hl = _mcs_diff_highlights(mols)
    drawer = rdMolDraw2D.MolDraw2DCairo(panel[0] * len(mols), panel[1], *panel)
    drawer.drawOptions().bondLineWidth = BOND_LINE_WIDTH
    prepared = [rdMolDraw2D.PrepareMolForDrawing(m) for m in mols]
    drawer.DrawMolecules(
        prepared,
        highlightAtoms=atom_hl,
        highlightBonds=bond_hl,
        legends=list(labels or [""] * len(mols)),
    )
    drawer.FinishDrawing()
    return drawer.GetDrawingText()


def render_comparison_svg(
    mols, labels=None, panel: tuple = CMP_PANEL
) -> str:
    """渲染分子比较图为SVG"""
    atom_hl, bond_hl = _mcs_diff_highlights(mols)
    drawer = rdMolDraw2D.MolDraw2DSVG(panel[0] * len(mols), panel[1], *panel)
    drawer.drawOptions().bondLineWidth = BOND_LINE_WIDTH
    prepared = [rdMolDraw2D.PrepareMolForDrawing(m) for m in mols]
    drawer.DrawMolecules(
        prepared,
        highlightAtoms=atom_hl,
        highlightBonds=bond_hl,
        legends=list(labels or [""] * len(mols)),
    )
    drawer.FinishDrawing()
    return drawer.GetDrawingText()
