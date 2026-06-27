# -*- coding: utf-8 -*-
"""
2D分子坐标生成模块

使用RDKit为分子生成2D坐标布局。
"""

from rdkit import Chem
from rdkit.Chem import AllChem


def generate_2d(mol: Chem.Mol) -> Chem.Mol:
    """
    为分子生成2D坐标

    Args:
        mol: RDKit分子对象

    Returns:
        带有2D坐标的分子对象
    """
    mol_copy = Chem.RWMol(mol)
    AllChem.Compute2DCoords(mol_copy)
    return mol_copy.GetMol()


def get_atom_positions(mol: Chem.Mol) -> list:
    """
    获取分子中所有原子的2D位置

    Args:
        mol: RDKit分子对象（需已有构象）

    Returns:
        原子坐标列表 [(x, y), ...]
    """
    conf = mol.GetConformer()
    positions = []
    for i in range(mol.GetNumAtoms()):
        pos = conf.GetAtomPosition(i)
        positions.append((pos.x, pos.y))
    return positions
