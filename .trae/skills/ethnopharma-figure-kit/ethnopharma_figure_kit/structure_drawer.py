# -*- coding: utf-8 -*-
"""
化学结构绘制模块

调用 RDKit 生成化合物结构图和反应式。
集成自 chemdraw-rdkit-server 的核心功能。
"""

import sys
from pathlib import Path
from typing import List

from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem
from rdkit.Chem.Draw import rdMolDraw2D

RDLogger.DisableLog("rdApp.error")

BOND_LINE_WIDTH = 2.0
MOL_SIZE = (1000, 800)
RXN_SIZE = (1600, 480)


def draw_structure(
    name_or_smiles: str,
    label: str = "",
    output_path: str = None,
    size: tuple = MOL_SIZE,
    annotate_stereo: bool = False,
) -> dict:
    """
    绘制单个化合物的2D结构图

    Args:
        name_or_smiles: 化合物名称或 SMILES
        label: 显示标签
        output_path: 输出文件路径
        size: 图像尺寸
        annotate_stereo: 是否标注立体化学

    Returns:
        包含 png_data 和文件路径的字典
    """
    mol = _resolve_molecule(name_or_smiles)
    if mol is None:
        return {"success": False, "error": f"无法解析: {name_or_smiles}"}

    AllChem.Compute2DCoords(mol)

    drawer = rdMolDraw2D.MolDraw2DCairo(*size)
    drawer.drawOptions().bondLineWidth = BOND_LINE_WIDTH
    if annotate_stereo:
        drawer.drawOptions().addStereoAnnotation = True

    display_name = label or name_or_smiles
    rdMolDraw2D.PrepareAndDrawMolecule(drawer, mol, legend=display_name)
    drawer.FinishDrawing()

    png_bytes = drawer.GetDrawingText()

    result = {
        "success": True,
        "smiles": Chem.MolToSmiles(mol),
        "name": display_name,
        "png_data": png_bytes,
    }

    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        Path(output_path).write_bytes(png_bytes)
        result["file_path"] = output_path

    return result


def draw_reaction_scheme(
    reactants: List[str],
    products: List[str],
    conditions: str = "",
    label: str = "",
    output_path: str = None,
) -> dict:
    """
    绘制反应式

    Args:
        reactants: 反应物列表（名称或SMILES）
        products: 产物列表
        conditions: 反应条件
        label: 显示标签
        output_path: 输出文件路径

    Returns:
        包含 png_data 和文件路径的字典
    """
    reactant_mols = []
    for r in reactants:
        mol = _resolve_molecule(r)
        if mol:
            AllChem.Compute2DCoords(mol)
            reactant_mols.append(mol)

    product_mols = []
    for p in products:
        mol = _resolve_molecule(p)
        if mol:
            AllChem.Compute2DCoords(mol)
            product_mols.append(mol)

    if not reactant_mols or not product_mols:
        return {"success": False, "error": "反应物或产物解析失败"}

    png_bytes = _render_reaction_png(reactant_mols, product_mols, conditions)

    result = {
        "success": True,
        "reactants": reactants,
        "products": products,
        "conditions": conditions,
        "png_data": png_bytes,
    }

    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        Path(output_path).write_bytes(png_bytes)
        result["file_path"] = output_path

    return result


def draw_multi_structures(
    compounds: List[str],
    labels: List[str] = None,
    output_path: str = None,
    cols: int = 3,
) -> dict:
    """
    绘制多个化合物结构并排显示

    Args:
        compounds: 化合物列表
        labels: 标签列表
        output_path: 输出文件路径
        cols: 列数

    Returns:
        包含 png_data 和文件路径的字典
    """
    mols = []
    for c in compounds:
        mol = _resolve_molecule(c)
        if mol:
            AllChem.Compute2DCoords(mol)
            mols.append(mol)

    if not mols:
        return {"success": False, "error": "没有成功解析的化合物"}

    n = len(mols)
    rows = (n + cols - 1) // cols
    panel_w, panel_h = 400, 350

    drawer = rdMolDraw2D.MolDraw2DCairo(panel_w * cols, panel_h * rows, panel_w, panel_h)
    drawer.drawOptions().bondLineWidth = BOND_LINE_WIDTH

    prepared = [rdMolDraw2D.PrepareMolForDrawing(m) for m in mols]
    legend_list = list(labels or compounds)[:n]

    drawer.DrawMolecules(prepared, legends=legend_list)
    drawer.FinishDrawing()

    png_bytes = drawer.GetDrawingText()

    result = {
        "success": True,
        "count": n,
        "png_data": png_bytes,
    }

    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        Path(output_path).write_bytes(png_bytes)
        result["file_path"] = output_path

    return result


def _resolve_molecule(name_or_smiles: str) -> Chem.Mol | None:
    """解析分子，优先 SMILES，失败则尝试 PubChem 查询"""
    candidate = name_or_smiles.strip()

    mol = Chem.MolFromSmiles(candidate)
    if mol is not None:
        return mol

    try:
        import requests
        from urllib.parse import quote

        url = (
            f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/"
            f"{quote(candidate, safe='')}/property/IsomericSMILES/JSON"
        )
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        props = resp.json().get("PropertyTable", {}).get("Properties", [])
        if props:
            smiles = props[0].get("IsomericSMILES")
            if smiles:
                return Chem.MolFromSmiles(smiles)
    except Exception:
        pass

    return None


def _render_reaction_png(reactants, products, conditions: str = "") -> bytes:
    """渲染反应式为 PNG"""
    from rdkit.Geometry import Point2D, Point3D

    LABEL_PAD = 0.9
    PLUS_GAP = 1.2
    ARROW_LENGTH = 4.0
    ARROW_PAD = 0.9

    def shifted_copy(mol, dx, dy):
        copy = Chem.Mol(mol)
        conf = copy.GetConformer()
        for i in range(copy.GetNumAtoms()):
            p = conf.GetAtomPosition(i)
            conf.SetAtomPosition(i, Point3D(p.x + dx, p.y + dy, 0.0))
        return copy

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
        placed.append(shifted_copy(mol, dx, dy))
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

    drawer = rdMolDraw2D.MolDraw2DCairo(*RXN_SIZE)
    drawer.drawOptions().bondLineWidth = BOND_LINE_WIDTH
    rdMolDraw2D.PrepareAndDrawMolecule(drawer, combined)
    drawer.SetColour((0.0, 0.0, 0.0))

    for px, py in plus_positions:
        drawer.DrawString("+", Point2D(px, py))

    drawer.DrawArrow(Point2D(arrow_tail, 0.0), Point2D(arrow_head, 0.0), True, 0.12)
    drawer.FinishDrawing()

    return drawer.GetDrawingText()
